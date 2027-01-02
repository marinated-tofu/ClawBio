"""Export snp-phewas' replication verdicts to Lean, and their space to JSON.

Two products, both derived by *running* the shipped code rather than by reading
it:

* `formal/lean/ClawBio/Phewas/Statuses.lean` — every row status the schema
  defines and, for each, what the shipped code answers about it: whether
  `cell_signal` treats it as usable, whether it is a tested status (the gate on
  whether `beta` and `neglog10_p` are copied onto the row at all), and which
  no-comparison verdict `_missing_kind` reports for it. It also carries the
  four strand-ambiguous allele pairs, the no-comparison priority order and
  `ALPHA`. A status added, moved between the tested / permanent / transient sets,
  or reclassified reaches the proofs without being retyped.

* `formal/snp-phewas/expected.generated.json` — every input of the six modelled
  spaces with the verdict expected for it. The expectations are a restatement of
  `cell_signal`, `verdict`, `three_way`, `orient`/`apply`, the row-building block
  of `_row_for` and `classify_pairs`, written against the exported statuses and
  independent of both the skill's functions and the Lean model, so that
  `tests/formal/test_snp_phewas_conformance.py` replaying them through the real
  functions compares two encodings rather than the code with itself, and
  `formal/scripts/snp_phewas_table.lean --check` ties the same file to the model.

Usage: python formal/scripts/export_snp_phewas.py [--check]
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / "skills" / "snp-phewas"
LEAN_OUT = ROOT / "formal" / "lean" / "ClawBio" / "Phewas" / "Statuses.lean"
JSON_OUT = ROOT / "formal" / "snp-phewas" / "expected.generated.json"

SIG_THRESHOLD = 130

BASES = ("A", "C", "G", "T")


def load(name: str):
    if str(SKILL_DIR) not in sys.path:
        sys.path.insert(0, str(SKILL_DIR))
    spec = importlib.util.spec_from_file_location(name, SKILL_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_modules():
    schema = load("snp_phewas_schema")
    orient = load("snp_phewas_orient")
    replication = load("snp_phewas_replication")
    return schema, orient, replication


def camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(w[:1].upper() + w[1:] for w in rest)


def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def blank_row(schema, status: str):
    """An `OutcomeRow` carrying only what `_missing_kind` and `cell_signal` read."""
    return schema.OutcomeRow(
        dataset_id="d", dataset_release="r", outcome_id="o", outcome_label="l",
        outcome_category_native="c", outcome_kind="binary", n_cases=None, n_controls=None,
        n_total=None, variant_id_grch38="1_1_C_T", variant_id_native="1:1", rs_id="rs1",
        effect_allele="T", other_allele="C", status=status,
    )


def derive(schema, orient, replication) -> dict:
    statuses = sorted(schema.ALL_STATUSES)
    usable = {s: s in replication.USABLE for s in statuses}
    tested = {s: s in schema.TESTED_STATUSES for s in statuses}
    missing = {s: replication._missing_kind(blank_row(schema, s)) for s in statuses}
    missing_no_row = replication._missing_kind(None)
    if missing_no_row not in replication.NO_COMPARISON:
        raise SystemExit(f"_missing_kind(None) returned {missing_no_row!r}")
    for s in statuses:
        if missing[s] not in replication.NO_COMPARISON:
            raise SystemExit(f"_missing_kind({s}) returned {missing[s]!r}, not a no-comparison verdict")
    if not any(usable.values()) or all(usable.values()):
        raise SystemExit("the status set no longer exercises both sides of USABLE")
    if set(missing.values()) != set(replication.NO_COMPARISON):
        raise SystemExit(
            f"the statuses no longer reach every no-comparison verdict: "
            f"{sorted(set(missing.values()))}"
        )
    if not any(tested[s] and not usable[s] for s in statuses):
        raise SystemExit("no status is tested but unusable; low_confidence used to be one")
    if not any(usable[s] and not tested[s] for s in statuses):
        raise SystemExit("no status is usable but untested; the API-censored one used to be")
    pairs = sorted(tuple(p) for p in orient.PALINDROMIC_PAIRS)
    if pairs != [("A", "T"), ("C", "G"), ("G", "C"), ("T", "A")]:
        raise SystemExit(f"the strand-ambiguous pairs moved: {pairs}")
    for a in BASES:
        if orient.complement(orient.complement(a)) != a:
            raise SystemExit(f"complement does not round-trip at {a}")
    return {
        "statuses": statuses,
        "usable": usable,
        "tested": tested,
        "missing": missing,
        "no_comparison": list(replication.NO_COMPARISON),
        "alpha": replication.ALPHA,
        "palindromic": pairs,
        "withheld_reason": schema.WITHHELD_PALINDROMIC_ORDER,
        "missing_no_row": missing_no_row,
    }




def render_lean(schema, orient, replication) -> str:
    d = derive(schema, orient, replication)
    names = [camel(s) for s in d["statuses"]]
    lines = [
        "-- Generated by formal/scripts/export_snp_phewas.py from",
        "-- skills/snp-phewas/snp_phewas_schema.py and snp_phewas_replication.py.",
        "-- Do not edit.",
        "--",
        "-- Derived by running the shipped code, not by reading it: every status below",
        "-- was put through the real `_missing_kind` on a bare `OutcomeRow`, and its",
        "-- membership of `USABLE` and `TESTED_STATUSES` read off the shipped sets.",
        "",
        "namespace ClawBio.Phewas",
        "",
        "/-- Every row status `snp_phewas_schema` defines. -/",
        "inductive Status where",
    ]
    lines += [f"  | {n}" for n in names]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "def allStatuses : List Status :=",
        "  [" + ", ".join(f"Status.{n}" for n in names) + "]",
        "",
        "/-- The `status` string each constructor stands for. -/",
        "def statusName : Status → String",
    ]
    lines += [
        f"  | Status.{camel(s)} => {lean_str(s)}" for s in d["statuses"]
    ]
    lines += [
        "",
        "/-- `status in USABLE`: a cell can join a verdict when the source tested the",
        "    outcome and gave a usable value, or when it is known to sit above p = 0.05. -/",
        "def usable : Status → Bool",
    ]
    lines += [
        f"  | Status.{camel(s)} => {'true' if d['usable'][s] else 'false'}"
        for s in d["statuses"]
    ]
    lines += [
        "",
        "/-- `status in TESTED_STATUSES`: the gate in `_row_for` on whether `beta` and",
        "    `neglog10_p` are copied onto the row at all. -/",
        "def testedStatus : Status → Bool",
    ]
    lines += [
        f"  | Status.{camel(s)} => {'true' if d['tested'][s] else 'false'}"
        for s in d["statuses"]
    ]
    lines += [
        "",
        "/-- The three verdicts that say a comparison could not be made, in the priority",
        "    order `NO_COMPARISON` gives them: the first one present decides. -/",
        "inductive NoComparison where",
    ]
    lines += [f"  | {camel(v)}" for v in d["no_comparison"]]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "def allNoComparison : List NoComparison :=",
        "  [" + ", ".join(f"NoComparison.{camel(v)}" for v in d["no_comparison"]) + "]",
        "",
        "def noComparisonName : NoComparison → String",
    ]
    lines += [f"  | NoComparison.{camel(v)} => {lean_str(v)}" for v in d["no_comparison"]]
    lines += [
        "",
        "/-- Priority: a lower rank wins when the two cells are missing for different",
        "    reasons. `next(v for v in NO_COMPARISON if v in kinds)`. -/",
        "def noComparisonRank : NoComparison → Nat",
    ]
    lines += [
        f"  | NoComparison.{camel(v)} => {i}" for i, v in enumerate(d["no_comparison"])
    ]
    lines += [
        "",
        "/-- `_missing_kind`: the no-comparison verdict an unusable status forces. An",
        "    absent row (no counterpart read at all) is `not_tested_in_one`. -/",
        "def missingKind : Status → NoComparison",
    ]
    lines += [
        f"  | Status.{camel(s)} => NoComparison.{camel(d['missing'][s])}"
        for s in d["statuses"]
    ]
    lines += [
        "",
        "/-- `_missing_kind(None)`. -/",
        f"def missingKindOfNoRow : NoComparison := NoComparison.{camel(d['missing_no_row'])}",
        "",
        "/-- The four strand-ambiguous (palindromic) SNV allele pairs, as ordered",
        f"    pairs: {', '.join(a + '/' + b for a, b in d['palindromic'])}. -/",
        "def palindromicPairs : List (String × String) :=",
        "  [" + ", ".join(f"({lean_str(a)}, {lean_str(b)})" for a, b in d["palindromic"])
        + "]",
        "",
        "/-- `ALPHA`, the family-wise rate the per-pair threshold is 0.05 / n of. It",
        "    enters the model only through the abstract significance threshold; see the",
        "    units note in `Verdicts.lean`. -/",
        f"def alphaNumerator : Int := {int(round(d['alpha'] * 1000))}",
        "def alphaDenominator : Int := 1000",
        "",
        "/-- The reason a swapped palindromic pair carries instead of a direction. -/",
        f"def withheldPalindromicOrder : String := {lean_str(d['withheld_reason'])}",
        "",
        "/-- -log10 p in hundredths at which a cell becomes significant in the model. -/",
        f"def sigThreshold : Int := {SIG_THRESHOLD}",
        "",
        "end ClawBio.Phewas",
        "",
    ]
    return "\n".join(lines)



NEGLOGP_GRID: list[int | None] = [None, 0, SIG_THRESHOLD - 1, SIG_THRESHOLD,
                                 SIG_THRESHOLD + 1, 5000]
BETA_GRID: list[int | None] = [None, -1000, 0, 1000]

ORIENT_CASES: list[tuple[str, str, str, str]] = [
    ("C", "T", "C", "T"),
    ("T", "C", "C", "T"),
    ("A", "T", "A", "T"),
    ("T", "A", "A", "T"),
    ("A", "G", "C", "T"),
]

SIGNALS: list[tuple[bool, bool, int | None]] = [
    (False, False, None),
    (False, False, None),
    (False, False, None),
    (True, False, None),
    (True, False, 1),
    (True, False, -1),
    (True, True, None),
    (True, True, 1),
    (True, True, -1),
]


def signal_specs(d: dict) -> list[dict]:
    """The nine cell signals, each with a row that produces it.

    The first three are the no-comparison kinds; the rest are tested cells at a
    -log10 p either side of the threshold with each possible sign.
    """
    by_kind = {}
    for s in d["statuses"]:
        if not d["usable"][s]:
            by_kind.setdefault(d["missing"][s], s)
    out = [
        {"missing": kind, "status": by_kind[kind], "neglog10_p_hundredths": None, "beta": None}
        for kind in d["no_comparison"]
    ]
    for significant in (False, True):
        for beta in (None, 1000, -1000):
            out.append({
                "missing": None,
                "status": "ok",
                "neglog10_p_hundredths": SIG_THRESHOLD + (1 if significant else -1),
                "beta": beta,
            })
    return out


def signal_of(d: dict, spec: dict) -> tuple[bool, bool, int | None]:
    """`cell_signal` as a triple. A restatement."""
    if spec["status"] is None or not d["usable"][spec["status"]]:
        return (False, False, None)
    if spec["status"] == "above_api_reporting_threshold" or spec["neglog10_p_hundredths"] is None:
        return (True, False, None)
    significant = spec["neglog10_p_hundredths"] > SIG_THRESHOLD
    beta = spec["beta"]
    sign = None if beta is None or beta == 0 else (1 if beta > 0 else -1)
    return (True, significant, sign)


def missing_of(d: dict, spec: dict) -> str | None:
    if spec["status"] is not None and d["usable"][spec["status"]]:
        return None
    if spec["status"] is None:
        return d["missing_no_row"]
    return d["missing"][spec["status"]]


def worst_missing(d: dict, kinds: list[str]) -> str:
    for v in d["no_comparison"]:
        if v in kinds:
            return v
    raise AssertionError(kinds)


def expected_verdict(d: dict, a: tuple, b: tuple, ka: str | None, kb: str | None) -> str:
    """`verdict`. A restatement."""
    if not (a[0] and b[0]):
        return worst_missing(d, [k for k, s in ((ka, a), (kb, b)) if not s[0]])
    if a[1] and b[1]:
        if a[2] is None or b[2] is None:
            return "direction_unknown"
        return "replicates" if a[2] == b[2] else "discordant"
    if a[1] or b[1]:
        sig, other = (a, b) if a[1] else (b, a)
        if sig[2] is not None and other[2] is not None and sig[2] == other[2]:
            return "concordant_one_significant"
        return "single_dataset_signal"
    return "both_null"


def expected_three_way(d: dict, cells: list[tuple], kinds: list[str | None]
                       ) -> tuple[str, tuple[int, int] | None]:
    """`three_way`. A restatement."""
    if not all(c[0] for c in cells):
        return worst_missing(d, [k for k, c in zip(kinds, cells) if not c[0]]), None
    sig = [i for i, c in enumerate(cells) if c[1]]
    signs = {cells[i][2] for i in sig}
    if len(sig) >= 2 and {1, -1} <= signs:
        return "discordant", None
    if len(sig) >= 2 and None in signs:
        return "direction_unknown", None
    if len(sig) == 3:
        return "replicates_in_all_three", None
    if len(sig) == 2:
        return "replicates_in_two", (sig[0], sig[1])
    if len(sig) == 1:
        return "significant_in_one_only", None
    return "null_in_all_three", None


def expected_orientation(d: dict, case: tuple[str, str, str, str]) -> dict:
    """`orient`. A restatement."""
    src_ref, src_alt, tgt_ref, tgt_alt = case
    s, t = (src_ref, src_alt), (tgt_ref, tgt_alt)
    palin = list(t) in [list(p) for p in d["palindromic"]]
    if s == t:
        return {"matches": True, "flip": False, "palindromic": palin, "withheld": False}
    if s == (t[1], t[0]):
        if palin and s != t:
            return {"matches": True, "flip": False, "palindromic": True, "withheld": True}
        return {"matches": True, "flip": True, "palindromic": palin, "withheld": False}
    return {"matches": False, "flip": False, "palindromic": palin, "withheld": False}


def expected_oriented_cell(d: dict, case: tuple[str, str, str, str], status: str,
                           src_beta: int | None, src_withheld: bool) -> dict:
    """The block of `_row_for` that puts a source record on the target allele.

    Returns the status, beta and -log10 p the row ends up carrying, with every
    source record significant so that a lost direction shows in the verdict.
    """
    ori = expected_orientation(d, case)
    if not ori["matches"]:
        return {"status": "allele_mismatch", "beta": None, "neglog10_p_hundredths": None,
                "flip_applied": False, "withheld": False}
    if not d["tested"][status]:
        return {"status": status, "beta": None, "neglog10_p_hundredths": None,
                "flip_applied": False, "withheld": False}
    beta = src_beta
    if ori["flip"] and beta is not None:
        beta = -beta
    withheld = ori["withheld"] or src_withheld
    if withheld:
        beta = None
    return {"status": status, "beta": beta, "neglog10_p_hundredths": SIG_THRESHOLD + 1,
            "flip_applied": ori["flip"] and not withheld, "withheld": withheld}


OVERLAP_PATTERNS = [(ab, ac, bc) for ab in (False, True) for ac in (False, True)
                    for bc in (False, True)]
PAIR_NAMES = (("a", "b"), ("a", "c"), ("b", "c"))


def expected_pairs(pattern: tuple[bool, bool, bool]) -> dict:
    compared = [p for p, over in zip(PAIR_NAMES, pattern) if not over]
    excluded = [p for p, over in zip(PAIR_NAMES, pattern) if over]
    return {"compared": compared, "excluded": excluded,
            "three_way_withheld": bool(excluded)}




def _row(fields: list[tuple[str, str]]) -> str:
    return "{" + ",".join(f'"{k}":{v}' for k, v in fields) + "}"


def _num(value: int | None) -> str:
    return "null" if value is None else str(value)


def _bool(value: bool) -> str:
    return "true" if value else "false"


def _q(value: str | None) -> str:
    return "null" if value is None else '"' + value + '"'


def _signal_json(s: tuple, kind: str | None) -> str:
    return _row([("tested", _bool(s[0])), ("significant", _bool(s[1])),
                 ("sign", _num(s[2])), ("missing", _q(kind))])


def json_rows(schema, orient, replication) -> list[str]:
    d = derive(schema, orient, replication)
    rows: list[str] = []

    cells: list[dict] = [{"status": None, "neglog10_p_hundredths": None, "beta": None}]
    for status in d["statuses"]:
        for p in NEGLOGP_GRID:
            for b in BETA_GRID:
                cells.append({"status": status, "neglog10_p_hundredths": p, "beta": b})
    for cell in cells:
        s = signal_of(d, cell)
        rows.append(_row([
            ("space", '"cell"'),
            ("status", _q(cell["status"])),
            ("neglog10_p_hundredths", _num(cell["neglog10_p_hundredths"])),
            ("beta", _num(cell["beta"])),
            ("signal", _signal_json(s, missing_of(d, cell))),
        ]))

    specs = signal_specs(d)
    sigs = [(signal_of(d, sp), missing_of(d, sp)) for sp in specs]
    for (sa, ka), spa in zip(sigs, specs):
        for (sb, kb), spb in zip(sigs, specs):
            rows.append(_row([
                ("space", '"verdict"'),
                ("a", _signal_json(sa, ka)),
                ("b", _signal_json(sb, kb)),
                ("a_status", _q(spa["status"])),
                ("b_status", _q(spb["status"])),
                ("a_neglog10_p_hundredths", _num(spa["neglog10_p_hundredths"])),
                ("b_neglog10_p_hundredths", _num(spb["neglog10_p_hundredths"])),
                ("a_beta", _num(spa["beta"])),
                ("b_beta", _num(spb["beta"])),
                ("verdict", '"' + expected_verdict(d, sa, sb, ka, kb) + '"'),
            ]))

    for i, ((sa, ka), spa) in enumerate(zip(sigs, specs)):
        for j, ((sb, kb), spb) in enumerate(zip(sigs, specs)):
            for k, ((sc, kc), spc) in enumerate(zip(sigs, specs)):
                cls, pair = expected_three_way(d, [sa, sb, sc], [ka, kb, kc])
                rows.append(_row([
                    ("space", '"three_way"'),
                    ("a", _signal_json(sa, ka)),
                    ("b", _signal_json(sb, kb)),
                    ("c", _signal_json(sc, kc)),
                    ("statuses", "[" + ",".join(_q(sp["status"]) for sp in (spa, spb, spc)) + "]"),
                    ("neglog10_p_hundredths",
                     "[" + ",".join(_num(sp["neglog10_p_hundredths"])
                                    for sp in (spa, spb, spc)) + "]"),
                    ("betas", "[" + ",".join(_num(sp["beta"]) for sp in (spa, spb, spc)) + "]"),
                    ("three_way", '"' + cls + '"'),
                    ("three_way_pair",
                     "null" if pair is None else f"[{pair[0]},{pair[1]}]"),
                ]))

    for src_ref in BASES:
        for src_alt in BASES:
            for tgt_ref in BASES:
                for tgt_alt in BASES:
                    case = (src_ref, src_alt, tgt_ref, tgt_alt)
                    o = expected_orientation(d, case)
                    rows.append(_row([
                        ("space", '"orientation"'),
                        ("src_ref", '"' + src_ref + '"'),
                        ("src_alt", '"' + src_alt + '"'),
                        ("tgt_ref", '"' + tgt_ref + '"'),
                        ("tgt_alt", '"' + tgt_alt + '"'),
                        ("matches", _bool(o["matches"])),
                        ("flip", _bool(o["flip"])),
                        ("palindromic", _bool(o["palindromic"])),
                        ("withheld", _bool(o["withheld"])),
                    ]))

    for case in ORIENT_CASES:
        for status in d["statuses"]:
            for src_beta in BETA_GRID:
                for src_withheld in (False, True):
                    got = expected_oriented_cell(d, case, status, src_beta, src_withheld)
                    s = signal_of(d, got)
                    rows.append(_row([
                        ("space", '"oriented"'),
                        ("src_ref", '"' + case[0] + '"'),
                        ("src_alt", '"' + case[1] + '"'),
                        ("tgt_ref", '"' + case[2] + '"'),
                        ("tgt_alt", '"' + case[3] + '"'),
                        ("source_status", '"' + status + '"'),
                        ("source_beta", _num(src_beta)),
                        ("source_direction_withheld", _bool(src_withheld)),
                        ("status", '"' + got["status"] + '"'),
                        ("beta", _num(got["beta"])),
                        ("neglog10_p_hundredths", _num(got["neglog10_p_hundredths"])),
                        ("flip_applied", _bool(got["flip_applied"])),
                        ("direction_withheld", _bool(got["withheld"])),
                        ("signal", _signal_json(s, missing_of(d, got))),
                    ]))

    for pattern in OVERLAP_PATTERNS:
        want = expected_pairs(pattern)
        rows.append(_row([
            ("space", '"pairs"'),
            ("overlap_ab", _bool(pattern[0])),
            ("overlap_ac", _bool(pattern[1])),
            ("overlap_bc", _bool(pattern[2])),
            ("compared", "[" + ",".join(f'["{a}","{b}"]' for a, b in want["compared"]) + "]"),
            ("excluded", "[" + ",".join(f'["{a}","{b}"]' for a, b in want["excluded"]) + "]"),
            ("three_way_withheld", _bool(want["three_way_withheld"])),
        ]))
    return rows


def render_json(schema, orient, replication) -> str:
    return "[" + ",\n".join(json_rows(schema, orient, replication)) + "]\n"


def main() -> None:
    modules = load_modules()
    products = [(LEAN_OUT, render_lean(*modules)), (JSON_OUT, render_json(*modules))]
    if "--check" in sys.argv:
        stale = [
            str(path)
            for path, text in products
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if stale:
            sys.exit("stale, run python formal/scripts/export_snp_phewas.py: " + ", ".join(stale))
        for path, _ in products:
            print(f"{path} is up to date")
        return
    for path, text in products:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
