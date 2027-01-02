"""Export clinical-variant-reporter's ACMG thresholds to Lean, and count the
inputs each proved rule's hypothesis covers.

Two jobs, both of them guards against a proof that has stopped meaning
anything:

``--check`` (no argument, or ``--check``)
    ``formal/lean/ClawBio/Acmg/Thresholds.lean`` is generated from
    ``skills/clinical-variant-reporter/acmg_engine.py``, so a threshold
    changed in the skill reaches the proofs without being retyped. The
    module-level constants are read by importing the real module; BP7's
    SpliceAI cutoff is a literal inside ``_eval_bp7`` and is read out of that
    function's AST, so a rename cannot leave a stale constant behind. The Lean
    model works on integers in fixed units (see ``Acmg/Criteria.lean``), and
    this script refuses to emit a file if a threshold stops being a whole
    number of those units rather than silently rounding a proof.

``--counts``
    ``formal/README.md`` asks that no rule be carried by a hypothesis nothing
    satisfies. This mode reads
    ``formal/clinical-variant-reporter/expected.generated.json`` -- the input
    space the Lean model itself emitted -- and counts the rows satisfying each
    conditional rule's hypothesis. It exits non-zero if any count is zero,
    because a rule nobody's input can trigger proves nothing. The counts are
    quoted in ``Acmg/Rules.lean``'s docstring.

Note on who writes what: the expected answers in ``expected.generated.json``
come from the *Lean* model, via
``lake env lean --run formal/scripts/clinical_variant_reporter_table.lean``.
They deliberately do not come from this script: a file written by the code
under test would make ``tests/formal/test_clinical_variant_reporter_conformance.py``
a tautology.

Usage:
    uv run --no-sync python formal/scripts/export_clinical_variant_reporter.py
    uv run --no-sync python formal/scripts/export_clinical_variant_reporter.py --check
    uv run --no-sync python formal/scripts/export_clinical_variant_reporter.py --counts
"""

from __future__ import annotations

import ast
import importlib.util
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "clinical-variant-reporter" / "acmg_engine.py"
OUT = ROOT / "formal" / "lean" / "ClawBio" / "Acmg" / "Thresholds.lean"
EXPECTED = ROOT / "formal" / "clinical-variant-reporter" / "expected.generated.json"

#: The model's units, as Criteria.lean documents them.
MILLIONTH = Fraction(1, 1_000_000)  # gnomAD allele frequencies
TENTH = Fraction(1, 10)  # CADD PHRED
HUNDREDTH = Fraction(1, 100)  # SpliceAI max delta


def _engine():
    spec = importlib.util.spec_from_file_location("acmg_engine_formal_export", SKILL)
    module = importlib.util.module_from_spec(spec)
    # The engine uses @dataclass, which looks its own module up in sys.modules.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def scaled(value: float, unit: Fraction, name: str) -> int:
    """`value` in whole `unit`s, or a loud failure."""
    exact = Fraction(str(value)) / unit
    if exact.denominator != 1:
        raise SystemExit(
            f"{name} = {value} is not a whole number of {unit}s. The Lean model in "
            f"formal/lean/ClawBio/Acmg/ works on integers in fixed units; widen the "
            f"unit there rather than rounding a proof."
        )
    return int(exact)


def _splice_cutoff() -> float:
    """BP7's SpliceAI cutoff, read out of `_eval_bp7`'s AST.

    It is a literal rather than a named constant, so importing the module
    cannot see it. The expected shape is pinned: exactly one comparison of
    `ev.spliceai_max_delta` against a numeric literal.
    """
    tree = ast.parse(SKILL.read_text(encoding="utf-8"))
    found: list[float] = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.FunctionDef) and node.name == "_eval_bp7"):
            continue
        for inner in ast.walk(node):
            if not isinstance(inner, ast.Compare):
                continue
            left = inner.left
            if not (
                isinstance(left, ast.Attribute) and left.attr == "spliceai_max_delta"
            ):
                continue
            if len(inner.ops) != 1:
                raise SystemExit(
                    "_eval_bp7 has a chained comparison on spliceai_max_delta; the Lean "
                    "model in formal/lean/ClawBio/Acmg/ must be updated by hand."
                )
            if isinstance(inner.ops[0], (ast.Is, ast.IsNot)):
                # `ev.spliceai_max_delta is None`, the absent-value guard, which
                # Criteria.lean mirrors as `Option.none`. Not a threshold.
                continue
            if not isinstance(inner.ops[0], ast.Lt):
                raise SystemExit(
                    "_eval_bp7 no longer compares spliceai_max_delta with `<`; "
                    "the Lean model in formal/lean/ClawBio/Acmg/ must be updated by hand."
                )
            target = inner.comparators[0]
            if not (isinstance(target, ast.Constant) and isinstance(target.value, (int, float))):
                raise SystemExit(f"_eval_bp7: not a numeric literal: {ast.dump(target)}")
            found.append(float(target.value))
    if len(found) != 1:
        raise SystemExit(
            f"_eval_bp7: expected exactly one spliceai_max_delta comparison, found {len(found)}"
        )
    return found[0]


def render() -> str:
    eng = _engine()
    splice = _splice_cutoff()
    rows = [
        (
            "ba1Af",
            scaled(eng.THRESHOLD_BA1_AF, MILLIONTH, "THRESHOLD_BA1_AF"),
            "Int",
            f"BA1 fires when the gnomAD AF is strictly above this (`THRESHOLD_BA1_AF`, {eng.THRESHOLD_BA1_AF:g}).",
        ),
        (
            "bs1Af",
            scaled(eng.THRESHOLD_BS1_AF, MILLIONTH, "THRESHOLD_BS1_AF"),
            "Int",
            f"BS1 fires when the gnomAD AF is strictly above this (`THRESHOLD_BS1_AF`, {eng.THRESHOLD_BS1_AF:g}).",
        ),
        (
            "pm2Af",
            scaled(eng.THRESHOLD_PM2_AF_DEFAULT, MILLIONTH, "THRESHOLD_PM2_AF_DEFAULT"),
            "Int",
            f"PM2 fires when the gnomAD AF is strictly below this (`THRESHOLD_PM2_AF_DEFAULT`, {eng.THRESHOLD_PM2_AF_DEFAULT:g}).",
        ),
        (
            "caddPathogenic",
            scaled(eng.THRESHOLD_CADD_PATHOGENIC, TENTH, "THRESHOLD_CADD_PATHOGENIC"),
            "Int",
            f"PP3 counts CADD when it is at or above this (`THRESHOLD_CADD_PATHOGENIC`, {eng.THRESHOLD_CADD_PATHOGENIC:g}).",
        ),
        (
            "caddBenign",
            scaled(eng.THRESHOLD_CADD_BENIGN, TENTH, "THRESHOLD_CADD_BENIGN"),
            "Int",
            f"BP4 counts CADD when it is strictly below this (`THRESHOLD_CADD_BENIGN`, {eng.THRESHOLD_CADD_BENIGN:g}).",
        ),
        (
            "clinvarMinStars",
            int(eng.CLINVAR_MIN_STARS),
            "Nat",
            "PS1, PP5 and BP6 need at least this many ClinVar review stars (`CLINVAR_MIN_STARS`).",
        ),
        (
            "spliceNoImpact",
            scaled(splice, HUNDREDTH, "_eval_bp7's SpliceAI cutoff"),
            "Int",
            f"BP7 treats a SpliceAI max delta strictly below this as no splice impact ({splice:g}).",
        ),
    ]

    lines = [
        "-- Generated by formal/scripts/export_clinical_variant_reporter.py. Do not edit.",
        "--",
        "-- The thresholds of skills/clinical-variant-reporter/acmg_engine.py, in the",
        "-- fixed units Criteria.lean works in: gnomAD allele frequencies in millionths,",
        "-- CADD PHRED in tenths, SpliceAI max delta in hundredths. Floats would make",
        "-- the monotonicity theorems in Rules.lean about the wrong thing.",
        "",
        "namespace ClawBio.Acmg",
        "",
    ]
    for name, value, typ, note in rows:
        lines.append(f"/-- {note} -/")
        lines.append(f"def {name} : {typ} := {value}")
        lines.append("")
    lines += ["end ClawBio.Acmg"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# --counts
# ---------------------------------------------------------------------------
def counts() -> int:
    if not EXPECTED.exists():
        raise SystemExit(
            f"{EXPECTED} is missing: run\n"
            "  cd formal/lean && lake env lean --run ../scripts/clinical_variant_reporter_table.lean"
        )
    table = json.loads(EXPECTED.read_text(encoding="utf-8"))
    evidence = table["evidence"]
    tallies = table["tallies"]

    #: The two shapes of ClinVar disagreement the model enumerates.
    CONFLICTING = ("Conflicting_interpretations_of_pathogenicity", "Benign/Pathogenic")

    def conflicting(row) -> bool:
        return row["clinvarScalar"] in CONFLICTING

    def no_in_silico(row) -> bool:
        return row["caddTenths"] is None and not row["sift"] and not row["polyphen"]

    hypotheses: list[tuple[str, str, int, int]] = [
        (
            "ba1OverridesEverythingEnumerated",
            "BA1 fired",
            sum(1 for r in evidence if "BA1" in r["triggered"]),
            len(evidence),
        ),
        (
            "ba1OverridesEverything (tally space)",
            "ba >= 1",
            sum(1 for r in tallies if r["tally"][4] >= 1),
            len(tallies),
        ),
        (
            "conflictingClinVarChangesNothing",
            "ClinVar is conflicting",
            sum(1 for r in evidence if conflicting(r)),
            len(evidence),
        ),
        (
            "conflictingClinVarAloneIsUncertain",
            "conflicting, nothing else",
            sum(
                1
                for r in evidence
                if conflicting(r)
                and r["consequence"] == "intron_variant"
                and no_in_silico(r)
                and r["afMillionths"] in (100, 10000)
            ),
            len(evidence),
        ),
        (
            "strongBenignPairIsBenign",
            "two strong benign criteria",
            sum(1 for r in tallies if r["tally"][5] >= 2),
            len(tallies),
        ),
        (
            "commonerStepsEnumerated",
            "a frequency is present, so the step up is a real comparison",
            sum(1 for r in evidence if r["afMillionths"] is not None),
            len(evidence),
        ),
        (
            "singleCriterionStepsEnumerated",
            "every tally, each of its seven strengths stepped by one",
            len(tallies),
            len(tallies),
        ),
    ]

    print(f"{len(evidence)} evidence inputs, {len(tallies)} tallies")
    empty = []
    for name, hypothesis, n, total in hypotheses:
        print(f"  {n:>7} / {total:<7}  {hypothesis}   [{name}]")
        if n == 0:
            empty.append(name)

    print("  classes reached:")
    for klass in (
        "Benign",
        "Likely Benign",
        "Uncertain Significance",
        "Likely Pathogenic",
        "Pathogenic",
    ):
        n = sum(1 for r in evidence if r["classification"] == klass)
        print(f"  {n:>7} {' ':>9}  {klass}")
        if n == 0:
            empty.append(f"class {klass} unreachable")

    if empty:
        print("\nVACUOUS: nothing satisfies", ", ".join(empty), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if "--counts" in sys.argv:
        sys.exit(counts())
    text = render()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            sys.exit(
                f"{OUT} is stale: run "
                "python formal/scripts/export_clinical_variant_reporter.py"
            )
        sys.exit(0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT}")
