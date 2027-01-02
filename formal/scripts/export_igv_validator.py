"""Export igv-validator's thresholds to Lean, and its verdict space to JSON.

Two products, both derived by *running* the shipped code rather than by reading
it:

* `formal/lean/ClawBio/Igv/Thresholds.lean` — the six read-count thresholds
  `flag_variant` applies, in the integer units the model works in, plus the
  read-end majority boundary, which is a literal in the flag expression rather
  than a named constant and is therefore *measured*: the script asks the real
  `flag_variant` for the smallest number of read-end alt reads that raises the
  flag, at several support counts, and refuses to emit anything if that is not
  the strict majority the model states. A threshold changed in the skill reaches
  the proofs without being retyped.

* `formal/igv-validator/expected.generated.json` — every input of the two
  modelled spaces with the verdict expected for it. The expectations are a
  restatement of the flag rules written against the exported thresholds,
  independent of both `flag_variant` and the Lean model, so that
  `tests/formal/test_igv_validator_conformance.py` replaying them through the
  real `flag_variant` compares two encodings rather than the code with itself,
  and `formal/scripts/igv_validator_table.lean --check` ties the same file to
  the model.

Usage: python formal/scripts/export_igv_validator.py [--check]
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "igv-validator" / "igv_validator.py"
LEAN_OUT = ROOT / "formal" / "lean" / "ClawBio" / "Igv" / "Thresholds.lean"
JSON_OUT = ROOT / "formal" / "igv-validator" / "expected.generated.json"

PCT_SCALE = 10

DEPTH_ALT: list[tuple[int, int]] = [
    (0, 0), (1, 0), (1, 1), (9, 3), (10, 0), (10, 1), (10, 2), (10, 3), (10, 4), (10, 5),
    (20, 1), (21, 1), (60, 3), (61, 3),
]

STRANDS = ("one", "both")

READ_ENDS = ("none", "half", "all")

NORMALS: list[tuple[int, int, int] | None] = [None] + [
    (depth, alt, other)
    for depth in (0, 9, 50)
    for alt in (0, 1)
    for other in (199, 200)
]

CALLERS: list[tuple[int, int] | None] = [None, (0, 20), (1, 20), (10, 20), (3, 10)]

FLAG_ORDER = ("normal_support", "low_support", "low_vaf", "strand_bias", "read_end",
              "low_depth", "germline_site", "caller_disagrees")


def load_module():
    spec = importlib.util.spec_from_file_location("igv_validator_export", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def tenths(value: float, what: str) -> int:
    scaled = value * PCT_SCALE
    if abs(scaled - round(scaled)) > 1e-9:
        raise SystemExit(
            f"{what} = {value} is not a whole number of tenths of a percentage point; the "
            f"Lean model works on Int and would have to round a proof"
        )
    return int(round(scaled))


def counts(depth: int, alt: int, alt_fwd: int, near_end: int, other=None) -> dict:
    """A count dict in the shape `count_variant` returns."""
    return {"depth": depth, "alt": alt, "alt_fwd": alt_fwd, "alt_rev": alt - alt_fwd,
            "alt_near_read_end": near_end, "alt_mean_mapq": 60, "other_allele_pct": other,
            "split": None, "discordant": None}


def measure_read_end_majority(module) -> None:
    """Pin the 0.5 in the read-end expression, which is a literal, to the code.

    The model says the flag fires when more than half of the supporting reads
    carry the alt base near a read end. The real `flag_variant` is asked for the
    smallest near-end count that raises it, at several support counts, and this
    refuses to go on if that is not the strict majority.
    """
    probe = module.Variant(id="p", chrom="1", pos=100, ref="C", alt="T", kind="snv")
    for alt in (2, 3, 4, 5, 10, 11):
        fired = [
            near
            for near in range(alt + 1)
            if "read_end" in module.flag_variant(probe, counts(100, alt, alt // 2, near), None)[0]
        ]
        if not fired:
            raise SystemExit(f"read_end never fires at {alt} supporting reads")
        smallest = min(fired)
        if not (2 * smallest > alt and 2 * (smallest - 1) <= alt):
            raise SystemExit(
                f"read_end first fires at {smallest} of {alt} near-end reads, which is not the "
                f"strict majority the model states"
            )
        if fired != list(range(smallest, alt + 1)):
            raise SystemExit(f"read_end is not monotone in the near-end count at {alt} reads")


def derive(module) -> dict:
    measure_read_end_majority(module)
    d = {
        "min_support": int(module.MIN_SUPPORT),
        "min_vaf_tenths": tenths(module.MIN_VAF, "MIN_VAF"),
        "low_depth": int(module.LOW_DEPTH),
        "strand_min": int(module.STRAND_MIN),
        "germline_other_tenths": tenths(module.GERMLINE_OTHER, "GERMLINE_OTHER"),
        "caller_vaf_diff_tenths": tenths(module.CALLER_VAF_DIFF, "CALLER_VAF_DIFF"),
    }
    if not 0 < d["min_support"] <= d["strand_min"]:
        raise SystemExit(f"MIN_SUPPORT and STRAND_MIN are no longer ordered: {d}")
    if not 0 < d["min_vaf_tenths"] < 1000:
        raise SystemExit(f"MIN_VAF is not a percentage: {module.MIN_VAF}")
    if d["low_depth"] <= d["min_support"]:
        raise SystemExit("LOW_DEPTH no longer exceeds MIN_SUPPORT; the depth floor means nothing")
    for (alt, depth) in [c for c in CALLERS if c]:
        exact = tenths(round(100 * alt / depth, 1), f"caller VAF for {alt}/{depth}")
        if exact * depth != 1000 * alt:
            raise SystemExit(
                f"the caller probe {alt}/{depth} does not have an exact one-decimal VAF; the "
                f"model compares integers and would have to round a proof"
            )
    return d


def render_lean(module) -> str:
    d = derive(module)
    lines = [
        "-- Generated by formal/scripts/export_igv_validator.py from",
        "-- skills/igv-validator/igv_validator.py. Do not edit.",
        "--",
        "-- The thresholds `flag_variant` applies, in the integer units the model works",
        "-- in: whole reads, and tenths of a percentage point for anything `_pct`",
        "-- rounds. The read-end majority is a literal in the flag expression rather",
        "-- than a named constant, so the script measures it against the real",
        "-- `flag_variant` instead of retyping it, and refuses to emit anything if the",
        "-- flag does not first fire at a strict majority.",
        "",
        "namespace ClawBio.Igv",
        "",
        "/-- `MIN_SUPPORT`: fewer supporting reads than this and the call is not",
        "    supported by the reads, whatever else is true. -/",
        f"def minSupport : Nat := {d['min_support']}",
        "",
        "/-- `MIN_VAF` in tenths of a percentage point: a supporting fraction under",
        "    this is `low_vaf`. -/",
        f"def minVafTenths : Int := {d['min_vaf_tenths']}",
        "",
        "/-- `LOW_DEPTH`: a tumor or normal depth under this is `low_depth`. -/",
        f"def lowDepth : Nat := {d['low_depth']}",
        "",
        "/-- `STRAND_MIN`: the single-strand check only applies from this many",
        "    supporting reads, because fewer cannot show a bias. -/",
        f"def strandMin : Nat := {d['strand_min']}",
        "",
        "/-- `GERMLINE_OTHER` in tenths of a percentage point: this much of the normal",
        "    carrying a third allele is `germline_site`. The test is inclusive. -/",
        f"def germlineOtherTenths : Int := {d['germline_other_tenths']}",
        "",
        "/-- `CALLER_VAF_DIFF` in tenths of a percentage point: more than this between",
        "    the caller's reported VAF and the BAM's is `caller_disagrees`. -/",
        f"def callerVafDiffTenths : Int := {d['caller_vaf_diff_tenths']}",
        "",
        "/-- One whole percent in tenths, for turning a count ratio into a percentage. -/",
        f"def pctScale : Int := {PCT_SCALE}",
        "",
        "end ClawBio.Igv",
        "",
    ]
    return "\n".join(lines)




def alt_fwd(strand: str, alt: int) -> int:
    return alt if strand == "one" else alt // 2


def near_end(read_end: str, alt: int) -> int:
    return {"none": 0, "half": alt // 2, "all": alt}[read_end]


def tumor_counts() -> list[tuple[int, int, int, int]]:
    """(depth, alt, alt_fwd, alt_near_read_end) for every modelled tumor."""
    return [
        (depth, alt, alt_fwd(strand, alt), near_end(read_end, alt))
        for depth, alt in DEPTH_ALT
        for strand in STRANDS
        for read_end in READ_ENDS
    ]


def with_extra_support(t: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """One more supporting read that carries no artifact signal.

    It goes on the strand that has fewer supporting reads, so it never creates a
    single-strand pattern, and it does not carry the alt base near a read end.
    """
    depth, alt, fwd, near = t
    return (depth + 1, alt + 1, fwd + 1 if 2 * fwd <= alt else fwd, near)


def with_extra_contradiction(t: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """One more read at the locus that does not support the call."""
    depth, alt, fwd, near = t
    return (depth + 1, alt, fwd, near)


def with_extra_biased_support(t: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """One more supporting read on the strand the others are already on."""
    depth, alt, fwd, near = t
    return (depth + 1, alt + 1, fwd + 1, near)


def base_inputs():
    for is_sv in (False, True):
        for t in tumor_counts():
            for normal in NORMALS:
                yield (is_sv, t, normal, None)


def verdict_inputs():
    base = list(base_inputs())
    return (
        base
        + [(sv, with_extra_support(t), n, c) for sv, t, n, c in base]
        + [(sv, with_extra_contradiction(t), n, c) for sv, t, n, c in base]
    )


def caller_inputs():
    for t in tumor_counts():
        for caller in CALLERS:
            yield (False, t, None, caller)


def caller_vaf_tenths(caller: tuple[int, int]) -> int:
    alt, depth = caller
    return (1000 * alt) // depth


def expected_flags(d: dict, is_sv: bool, t, normal, caller) -> tuple[list[str], str]:
    """`flag_variant`, restated against the exported thresholds."""
    depth, alt, fwd, near = t
    rev = alt - fwd
    if depth == 0:
        return ["no_coverage"], "no_coverage"
    flags = []
    if normal is not None and normal[1] > 0:
        flags.append("normal_support")
    if alt < d["min_support"]:
        flags.append("low_support")
    if 1000 * alt < d["min_vaf_tenths"] * depth:
        flags.append("low_vaf")
    if not is_sv and alt >= d["strand_min"] and min(fwd, rev) == 0:
        flags.append("strand_bias")
    if not is_sv and alt and 2 * near > alt:
        flags.append("read_end")
    if depth < d["low_depth"] or (normal is not None and normal[0] < d["low_depth"]):
        flags.append("low_depth")
    if normal is not None and normal[2] >= d["germline_other_tenths"]:
        flags.append("germline_site")
    if caller is not None and caller[1] and (
        abs(1000 * alt - caller_vaf_tenths(caller) * depth) > d["caller_vaf_diff_tenths"] * depth
        or (caller[0] >= d["min_support"] and alt == 0)
    ):
        flags.append("caller_disagrees")
    status = "insufficient" if alt < d["min_support"] else ("flagged" if flags else "supported")
    return flags, status


def _row(fields: list[tuple[str, str]]) -> str:
    return "{" + ",".join(f'"{k}":{v}' for k, v in fields) + "}"


def _num(value: int | None) -> str:
    return "null" if value is None else str(value)


def tumor_json(t) -> str:
    depth, alt, fwd, near = t
    return _row([("depth", str(depth)), ("alt", str(alt)), ("alt_fwd", str(fwd)),
                 ("alt_rev", str(alt - fwd)), ("alt_near_read_end", str(near))])


def normal_json(normal) -> str:
    if normal is None:
        return "null"
    depth, alt, other = normal
    return _row([("depth", str(depth)), ("alt", str(alt)), ("other_allele_tenths", str(other))])


def caller_json(caller) -> str:
    if caller is None:
        return "null"
    alt, depth = caller
    return _row([("alt", str(alt)), ("depth", str(depth)),
                 ("vaf_tenths", str(caller_vaf_tenths(caller)))])


def row_for(d: dict, space: str, is_sv: bool, t, normal, caller) -> str:
    flags, status = expected_flags(d, is_sv, t, normal, caller)
    return _row([
        ("space", '"' + space + '"'),
        ("is_sv", "true" if is_sv else "false"),
        ("tumor", tumor_json(t)),
        ("normal", normal_json(normal)),
        ("caller", caller_json(caller)),
        ("flags", "[" + ",".join('"' + f + '"' for f in flags) + "]"),
        ("status", '"' + status + '"'),
    ])


def json_rows(module) -> list[str]:
    d = derive(module)
    rows = [row_for(d, "verdict", *i) for i in verdict_inputs()]
    rows += [row_for(d, "caller", *i) for i in caller_inputs()]
    return rows


def render_json(module) -> str:
    return "[" + ",\n".join(json_rows(module)) + "]\n"


def main() -> None:
    module = load_module()
    products = [(LEAN_OUT, render_lean(module)), (JSON_OUT, render_json(module))]
    if "--check" in sys.argv:
        stale = [
            str(path)
            for path, text in products
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if stale:
            sys.exit("stale, run python formal/scripts/export_igv_validator.py: " + ", ".join(stale))
        for path, _ in products:
            print(f"{path} is up to date")
        return
    for path, text in products:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
