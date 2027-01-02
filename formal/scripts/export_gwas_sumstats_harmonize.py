"""Export gwas-sumstats-harmonize's allele facts to Lean, and its spaces to JSON.

Two products, both derived by *running* the shipped code rather than by reading
it:

* `formal/lean/ClawBio/GwasHarmonize/Alleles.lean` — the modelled alleles, what
  the real `complement` answers for each, which pairs the real `is_palindromic`
  calls palindromic, and the ambiguity band `PALINDROMIC_BAND` in thousandths.
  A band edge moved or the palindromic test changed in the skill reaches the
  proofs without being retyped, and the script refuses to emit a band edge that
  is not a whole number of thousandths rather than rounding a proof.

* `formal/gwas-sumstats-harmonize/expected.generated.json` — every input of the
  three modelled spaces with the decision expected for it. The expectations are
  a restatement of the alignment rules written against the exported constants,
  independent of both the skill's functions and the Lean model, so that
  `tests/formal/test_gwas_sumstats_harmonize_conformance.py` replaying them
  through the real `classify_alignment`, `resolve_palindromic` and `align`
  compares two encodings rather than the code with itself, and
  `formal/scripts/gwas_sumstats_harmonize_table.lean --check` ties the same file
  to the model.

Usage: python formal/scripts/export_gwas_sumstats_harmonize.py [--check]
"""

from __future__ import annotations

import importlib.util
import itertools
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "gwas-sumstats-harmonize"
LIB_PATH = SKILL / "workflow" / "scripts" / "lib" / "harmonize_lib.py"
LEAN_OUT = ROOT / "formal" / "lean" / "ClawBio" / "GwasHarmonize" / "Alleles.lean"
JSON_OUT = ROOT / "formal" / "gwas-sumstats-harmonize" / "expected.generated.json"

SCALE = 1_000

ALLELES: list[tuple[str, str]] = [
    ("A", "A"),
    ("C", "C"),
    ("G", "G"),
    ("T", "T"),
    ("AG", "AG"),
    ("CT", "CT"),
    ("AT", "AT"),
]

FREQ_GRID: list[int | None] = [None, 0, 399, 400, 401, 500, 599, 600, 601, 1_000]

ROW_PROBES: list[tuple[str, str, int | None, int]] = [
    ("G", "A", 300, 250),
    ("A", "G", 300, 250),
    ("C", "T", 300, 250),
    ("A", "T", 300, 250),
    ("A", "T", 500, 250),
    ("A", "T", None, 250),
    ("AG", "CT", 300, 250),
    ("AG", "CT", None, 250),
    ("G", "A", None, 250),
    ("AT", "A", 300, 250),
]

CANDIDATE_PROBES: list[list[tuple[str, str, int | None]]] = [
    [],
    [("A", "G", 300)],
    [("A", "T", 300)],
    [("A", "T", 500)],
    [("AG", "CT", 300)],
    [("A", "C", 300)],
    [("A", "C", 300), ("A", "G", 300)],
    [("A", "T", None), ("A", "G", 300)],
]

CASES = ("aligned", "swapped", "strand_flipped", "strand_flipped_swapped", "palindromic", "mismatch")


def load_lib():
    spec = importlib.util.spec_from_file_location("gwas_harmonize_lib_export", LIB_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def thousandths(value: float, what: str) -> int:
    scaled = value * SCALE
    if abs(scaled - round(scaled)) > 1e-9:
        raise SystemExit(
            f"{what} = {value} is not a whole number of thousandths; the Lean model "
            f"works on Int and would have to round a proof"
        )
    return int(round(scaled))


def derive(lib) -> dict:
    """Run the shipped allele logic on every modelled allele and pair."""
    names = [name for name, _ in ALLELES]
    texts = dict(ALLELES)
    comp = {name: lib.complement(texts[name]) for name in names}
    for name, answer in comp.items():
        if answer not in texts.values():
            raise SystemExit(
                f"complement({texts[name]!r}) = {answer!r} is outside the modelled allele "
                f"set, which must be closed under reverse complement"
            )
    comp_ctor = {name: next(n for n, t in ALLELES if t == comp[name]) for name in names}

    palindromic = {
        (a, b): bool(lib.is_palindromic(texts[a], texts[b])) for a in names for b in names
    }
    for (a, b), answer in palindromic.items():
        if answer != (comp_ctor[a] == b):
            raise SystemExit(
                f"is_palindromic({texts[a]!r}, {texts[b]!r}) = {answer}, but "
                f"complement({texts[a]!r}) == {texts[b]!r} is {comp_ctor[a] == b}: the model "
                f"defines the palindromic test as reverse complement equality and would drift"
            )
    if not any(palindromic[(a, b)] for a in names for b in names if len(texts[a]) > 1):
        raise SystemExit(
            "no multi-base pair is palindromic: the modelled alleles no longer exercise the "
            "MNV palindrome, which is the defect this model was written for"
        )
    if not any(not palindromic[(a, b)] for a in names for b in names):
        raise SystemExit("every modelled pair is palindromic; the space does not separate the cases")

    lo, hi = lib.PALINDROMIC_BAND
    lo_t, hi_t = thousandths(lo, "PALINDROMIC_BAND low"), thousandths(hi, "PALINDROMIC_BAND high")
    if not 0 < lo_t < SCALE // 2 < hi_t < SCALE:
        raise SystemExit(f"the ambiguity band does not straddle one half: {lo_t}, {hi_t}")
    return {"comp": comp_ctor, "palindromic": palindromic, "lo": lo_t, "hi": hi_t, "texts": texts}


def render_lean(lib) -> str:
    d = derive(lib)
    lines = [
        "-- Generated by formal/scripts/export_gwas_sumstats_harmonize.py from",
        "-- skills/gwas-sumstats-harmonize/workflow/scripts/lib/harmonize_lib.py. Do not edit.",
        "--",
        "-- Derived by running the shipped code, not by reading it: every allele below",
        "-- was passed through the real `complement`, every pair through the real",
        "-- `is_palindromic`, and the band edges are `PALINDROMIC_BAND` in thousandths.",
        "-- The script refuses to emit an allele whose reverse complement leaves the",
        "-- modelled set, or a palindromic answer that disagrees with reverse-complement",
        "-- equality, which is how the model defines the test.",
        "",
        "namespace ClawBio.GwasHarmonize",
        "",
        "/-- The alleles the model covers: four bases and three multi-base alleles,",
        "    closed under reverse complement. -/",
        "inductive Allele where",
    ]
    lines += [f"  | {name}" for name, _ in ALLELES]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "def allAlleles : List Allele :=",
        "  [" + ", ".join(f"Allele.{name}" for name, _ in ALLELES) + "]",
        "",
        "/-- The allele string each constructor stands for. -/",
        "def alleleText : Allele → String",
    ]
    lines += [f"  | Allele.{name} => {lean_str(text)}" for name, text in ALLELES]
    lines += [
        "",
        "/-- `complement`: the same allele read off the other strand. -/",
        "def revComp : Allele → Allele",
    ]
    lines += [f"  | Allele.{name} => Allele.{d['comp'][name]}" for name, _ in ALLELES]
    lines += [
        "",
        "/-- `is_palindromic`: the pair is its own reverse complement, so the strand",
        "    cannot be read off the alleles. The export script checks this definition",
        "    against the shipped predicate on every modelled pair. -/",
        "def isPalindromic (a b : Allele) : Bool := revComp a == b",
        "",
        "/-- `PALINDROMIC_BAND` in thousandths: a frequency at or inside these edges is",
        "    too close to one half to say which allele is which. -/",
        f"def bandLo : Int := {d['lo']}",
        f"def bandHi : Int := {d['hi']}",
        "",
        "/-- One whole frequency unit (1.0) in thousandths, for `1 - EAF`. -/",
        f"def freqOne : Int := {SCALE}",
        "",
        "end ClawBio.GwasHarmonize",
        "",
    ]
    return "\n".join(lines)




def expected_case(d: dict, ea: str, nea: str, ref: str, alt: str) -> str:
    """`classify_alignment`, restated against the exported allele facts."""
    if d["palindromic"][(ea, nea)]:
        same = (ea == ref and nea == alt) or (ea == alt and nea == ref)
        return "palindromic" if same else "mismatch"
    if (ea, nea) == (alt, ref):
        return "aligned"
    if (ea, nea) == (ref, alt):
        return "swapped"
    cea, cnea = d["comp"][ea], d["comp"][nea]
    if (cea, cnea) == (alt, ref):
        return "strand_flipped"
    if (cea, cnea) == (ref, alt):
        return "strand_flipped_swapped"
    return "mismatch"


def expected_resolution(d: dict, ea: str, alt: str, eaf: int | None, af: int | None) -> str | None:
    """`resolve_palindromic`, restated. None means the strand cannot be decided."""
    if eaf is None or af is None or d["lo"] <= eaf <= d["hi"] or d["lo"] <= af <= d["hi"]:
        return None
    half = SCALE // 2
    ea_is_alt = (eaf > half) == (af > half)
    if ea == alt:
        return "aligned" if ea_is_alt else "strand_flipped_swapped"
    return "strand_flipped" if ea_is_alt else "swapped"


def apply_case(d: dict, case: str, ea: str, nea: str, eaf: int | None, beta: int):
    """The operation `align` applies for a case: flip the strand, then swap."""
    if case.startswith("strand_flipped"):
        ea, nea = d["comp"][ea], d["comp"][nea]
    if case.endswith("swapped"):
        ea, nea = nea, ea
        beta = -beta
        if eaf is not None:
            eaf = SCALE - eaf
    return ea, nea, eaf, beta


def expected_alignment(d: dict, row, candidates, drop_unmatched: bool) -> dict:
    """`align` plus the not-in-reference branch of `align_reference.main`."""
    ea, nea, eaf, beta = row
    if not candidates:
        return {"outcome": "kept_unaligned" if not drop_unmatched else "dropped_not_in_reference",
                "op": None, "ea": ea, "nea": nea, "eaf": eaf, "beta": beta, "filled": False,
                "matched": None}
    unresolved = False
    for ref, alt, af in candidates:
        case = expected_case(d, ea, nea, ref, alt)
        if case == "palindromic":
            case = expected_resolution(d, ea, alt, eaf, af)
            if case is None:
                unresolved = True
                continue
        if case == "mismatch":
            continue
        o_ea, o_nea, o_eaf, o_beta = apply_case(d, case, ea, nea, eaf, beta)
        filled = o_eaf is None and af is not None
        if filled:
            o_eaf = af
        return {"outcome": "aligned", "op": case, "ea": o_ea, "nea": o_nea, "eaf": o_eaf,
                "beta": o_beta, "filled": filled, "matched": [ref, alt, af]}
    return {"outcome": "dropped_palindromic_unresolved" if unresolved else "dropped_mismatch",
            "op": None, "ea": ea, "nea": nea, "eaf": eaf, "beta": beta, "filled": False,
            "matched": None}


def quadruples() -> list[tuple[str, str, str, str]]:
    names = [name for name, _ in ALLELES]
    return list(itertools.product(names, repeat=4))


def palindromic_quadruples(d: dict) -> list[tuple[str, str, str, str]]:
    return [q for q in quadruples() if expected_case(d, *q) == "palindromic"]


def resolution_inputs(d: dict):
    for ea, nea, ref, alt in palindromic_quadruples(d):
        for eaf in FREQ_GRID:
            for af in FREQ_GRID:
                yield (ea, nea, ref, alt, eaf, af)


def alignment_inputs():
    for drop_unmatched in (True, False):
        for row in ROW_PROBES:
            for candidates in CANDIDATE_PROBES:
                yield (drop_unmatched, row, candidates)


def _row(fields: list[tuple[str, str]]) -> str:
    return "{" + ",".join(f'"{k}":{v}' for k, v in fields) + "}"


def _num(value: int | None) -> str:
    return "null" if value is None else str(value)


def _q(value: str | None) -> str:
    return "null" if value is None else '"' + value + '"'


def freq_text(thousandths_value: int | None) -> str | None:
    """The frequency as an exact decimal string, so `float()` sees what it means."""
    if thousandths_value is None:
        return None
    return str(Decimal(thousandths_value) / Decimal(SCALE))


def candidate_json(d: dict, candidate) -> str:
    ref, alt, af = candidate
    return _row([("ref", lean_str(d["texts"][ref])), ("alt", lean_str(d["texts"][alt])),
                 ("af_thousandths", _num(af))])


def row_json(d: dict, row) -> str:
    ea, nea, eaf, beta = row
    return _row([("ea", lean_str(d["texts"][ea])), ("nea", lean_str(d["texts"][nea])),
                 ("eaf_thousandths", _num(eaf)), ("beta_thousandths", _num(beta))])


def json_rows(lib) -> list[str]:
    d = derive(lib)
    texts = d["texts"]
    rows: list[str] = []

    for ea, nea, ref, alt in quadruples():
        rows.append(_row([
            ("space", '"classify"'),
            ("ea", lean_str(texts[ea])), ("nea", lean_str(texts[nea])),
            ("ref", lean_str(texts[ref])), ("alt", lean_str(texts[alt])),
            ("palindromic_pair", "true" if d["palindromic"][(ea, nea)] else "false"),
            ("case", '"' + expected_case(d, ea, nea, ref, alt) + '"'),
        ]))

    for ea, nea, ref, alt, eaf, af in resolution_inputs(d):
        rows.append(_row([
            ("space", '"resolve"'),
            ("ea", lean_str(texts[ea])), ("nea", lean_str(texts[nea])),
            ("ref", lean_str(texts[ref])), ("alt", lean_str(texts[alt])),
            ("eaf_thousandths", _num(eaf)), ("af_thousandths", _num(af)),
            ("case", _q(expected_resolution(d, ea, alt, eaf, af))),
        ]))

    for drop_unmatched, row, candidates in alignment_inputs():
        out = expected_alignment(d, row, candidates, drop_unmatched)
        rows.append(_row([
            ("space", '"align"'),
            ("drop_unmatched", "true" if drop_unmatched else "false"),
            ("row", row_json(d, row)),
            ("candidates", "[" + ",".join(candidate_json(d, c) for c in candidates) + "]"),
            ("outcome", '"' + out["outcome"] + '"'),
            ("op", _q(out["op"])),
            ("out_ea", lean_str(texts[out["ea"]])),
            ("out_nea", lean_str(texts[out["nea"]])),
            ("out_eaf_thousandths", _num(out["eaf"])),
            ("out_beta_thousandths", _num(out["beta"])),
            ("eaf_filled", "true" if out["filled"] else "false"),
        ]))
    return rows


def render_json(lib) -> str:
    return "[" + ",\n".join(json_rows(lib)) + "]\n"


def main() -> None:
    lib = load_lib()
    products = [(LEAN_OUT, render_lean(lib)), (JSON_OUT, render_json(lib))]
    if "--check" in sys.argv:
        stale = [
            str(path)
            for path, text in products
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if stale:
            sys.exit(
                "stale, run python formal/scripts/export_gwas_sumstats_harmonize.py: "
                + ", ".join(stale)
            )
        for path, _ in products:
            print(f"{path} is up to date")
        return
    for path, text in products:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
