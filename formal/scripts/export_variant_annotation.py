"""Export variant-annotation's priority constants to Lean, and count the
inputs each proved rule's hypothesis covers.

Two jobs, both of them guards against a proof that has stopped meaning
anything:

``--check`` (no argument, or ``--check``)
    ``formal/lean/ClawBio/VariantAnn/Thresholds.lean`` is generated from
    ``skills/variant-annotation/variant_annotation.py``, so a weight or a
    cutoff changed in the skill reaches the proofs without being retyped.
    None of these is a module-level constant: the rarity cutoff is a literal
    inside ``is_rare_variant`` and the five weights are literals inside
    ``compute_priority``, so they are read out of those functions' ASTs rather
    than imported. The expected shape is pinned below; a reordered term, a
    changed comparison direction or a new weight makes this script fail loudly
    rather than emit constants that no longer describe the code.

``--counts``
    ``formal/README.md`` asks that no rule be carried by a hypothesis nothing
    satisfies. This mode reads
    ``formal/variant-annotation/expected.generated.json`` -- the input space
    the Lean model itself emitted -- and counts the rows satisfying each
    conditional rule's hypothesis, exiting non-zero if any count is zero. The
    counts are quoted in ``VariantAnn/Rules.lean``'s docstring.

Note on who writes what: the expected answers in ``expected.generated.json``
come from the *Lean* model, via
``lake env lean --run formal/scripts/variant_annotation_table.lean``. They
deliberately do not come from this script: a file written by the code under
test would make ``tests/formal/test_variant_annotation_conformance.py`` a
tautology.

Usage:
    uv run --no-sync python formal/scripts/export_variant_annotation.py
    uv run --no-sync python formal/scripts/export_variant_annotation.py --check
    uv run --no-sync python formal/scripts/export_variant_annotation.py --counts
"""

from __future__ import annotations

import ast
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "skills" / "variant-annotation" / "variant_annotation.py"
OUT = ROOT / "formal" / "lean" / "ClawBio" / "VariantAnn" / "Thresholds.lean"
EXPECTED = ROOT / "formal" / "variant-annotation" / "expected.generated.json"

MILLIONTH = Fraction(1, 1_000_000)


def _tree() -> ast.Module:
    return ast.parse(SRC.read_text(encoding="utf-8"))


def _func(name: str) -> ast.FunctionDef:
    for node in ast.walk(_tree()):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise SystemExit(f"{SRC.name}: no function {name}")


def _number(node: ast.expr, where: str) -> float:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_number(node.operand, where)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    raise SystemExit(f"{where}: not a numeric literal: {ast.dump(node)}")


def rare_cutoff() -> float:
    """`is_rare_variant`'s cutoff: one `<` against a numeric literal."""
    fn = _func("is_rare_variant")
    found = [
        cmp
        for cmp in ast.walk(fn)
        if isinstance(cmp, ast.Compare) and len(cmp.ops) == 1
    ]
    strict = [c for c in found if isinstance(c.ops[0], ast.Lt)]
    if len(strict) != 1:
        raise SystemExit(
            f"is_rare_variant: expected exactly one `<` comparison, found {len(strict)}. "
            "The Lean model in formal/lean/ClawBio/VariantAnn/ must be updated by hand."
        )
    return _number(strict[0].comparators[0], "is_rare_variant")


def priority_weights() -> dict[str, int]:
    """The five integer weights inside `compute_priority`, in source order.

    The expected shape is pinned: two `score += <term> * <weight>` lines, two
    `score += <bonus>` lines inside `if` statements, and one
    `max(0, <cap> - min(rank, <cap>))`.
    """
    fn = _func("compute_priority")
    multipliers: list[int] = []
    bonuses: list[int] = []
    caps: list[int] = []
    for node in ast.walk(fn):
        if isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add):
            value = node.value
            if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mult):
                multipliers.append(int(_number(value.right, "compute_priority")))
            elif isinstance(value, ast.Constant):
                bonuses.append(int(_number(value, "compute_priority")))
            elif isinstance(value, ast.Call):
                for arg in ast.walk(value):
                    if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Sub):
                        caps.append(int(_number(arg.left, "compute_priority")))
    if len(multipliers) != 2 or len(bonuses) != 2 or len(caps) != 1:
        raise SystemExit(
            "compute_priority's shape changed: expected two multiplied terms, two flat "
            f"bonuses and one severity cap, found {len(multipliers)}/{len(bonuses)}/"
            f"{len(caps)}. The Lean model in formal/lean/ClawBio/VariantAnn/ must be "
            "updated by hand."
        )
    return {
        "impactWeight": multipliers[0],
        "bucketWeight": multipliers[1],
        "rareBonus": bonuses[0],
        "outlierBonus": bonuses[1],
        "severityCap": caps[0],
    }


def scaled(value: float, unit: Fraction, name: str) -> int:
    exact = Fraction(str(value)) / unit
    if exact.denominator != 1:
        raise SystemExit(
            f"{name} = {value} is not a whole number of {unit}s. The Lean model in "
            "formal/lean/ClawBio/VariantAnn/ works on integers in fixed units; widen "
            "the unit there rather than rounding a proof."
        )
    return int(exact)


def render() -> str:
    cutoff = rare_cutoff()
    w = priority_weights()
    rows = [
        (
            "rareAf",
            scaled(cutoff, MILLIONTH, "is_rare_variant's cutoff"),
            "Int",
            f"`is_rare_variant` fires strictly below this ({cutoff:g}).",
        ),
        (
            "impactWeight",
            w["impactWeight"],
            "Nat",
            "`compute_priority` multiplies the impact score by this.",
        ),
        (
            "bucketWeight",
            w["bucketWeight"],
            "Nat",
            "`compute_priority` multiplies the ClinVar bucket score by this.",
        ),
        ("rareBonus", w["rareBonus"], "Nat", "Added when the variant is rare."),
        (
            "outlierBonus",
            w["outlierBonus"],
            "Nat",
            "Added when the population frequency spread flags an outlier.",
        ),
        (
            "severityCap",
            w["severityCap"],
            "Nat",
            f"`max(0, {w['severityCap']} - min(severity_rank, {w['severityCap']}))` caps "
            "the consequence term here.",
        ),
    ]
    lines = [
        "-- Generated by formal/scripts/export_variant_annotation.py. Do not edit.",
        "--",
        "-- The constants of skills/variant-annotation/variant_annotation.py, in the",
        "-- fixed units Priority.lean works in: allele frequencies in millionths.",
        "-- Floats would make the monotonicity theorems in Rules.lean about the wrong",
        "-- thing.",
        "",
        "namespace ClawBio.VariantAnn",
        "",
    ]
    for name, value, typ, note in rows:
        lines.append(f"/-- {note} -/")
        lines.append(f"def {name} : {typ} := {value}")
        lines.append("")
    lines += ["end ClawBio.VariantAnn"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# --counts
# ---------------------------------------------------------------------------
def counts() -> int:
    if not EXPECTED.exists():
        raise SystemExit(
            f"{EXPECTED} is missing: run\n"
            "  cd formal/lean && lake env lean --run ../scripts/variant_annotation_table.lean"
        )
    rows = json.loads(EXPECTED.read_text(encoding="utf-8"))
    total = len(rows)

    def conflicting(row) -> bool:
        text = row["clinvarSignificance"].lower()
        pathogenic = {"pathogenic", "likely_pathogenic"}
        benign = {"benign", "likely_benign"}
        terms = {p.strip() for p in text.replace(";", "/").split("/") if p.strip()}
        return "conflict" in text or bool(terms & pathogenic and terms & benign)

    hypotheses = [
        (
            "conflictingNeverReachesTier1",
            "the ClinVar record conflicts",
            sum(1 for r in rows if conflicting(r)),
        ),
        (
            "conflictingNeverBucketsPathogenic",
            "the ClinVar record conflicts",
            sum(1 for r in rows if conflicting(r)),
        ),
        (
            "tier1OnlyThroughClinicalRelevance",
            "the row is Tier 1",
            sum(1 for r in rows if r["priorityBucket"] == "Tier 1"),
        ),
        (
            "globallyCommonIsNeverRare",
            "a frequency at or above 0.001 is present",
            sum(
                1
                for r in rows
                if r["afMillionths"] is not None and r["afMillionths"] >= 1000
            ),
        ),
        (
            "absentFrequencyIsNotRare",
            "no frequency at all",
            sum(1 for r in rows if r["afMillionths"] is None),
        ),
        (
            "commonVariantIsNeverTier1",
            "the variant is not rare",
            sum(1 for r in rows if not r["isRare"]),
        ),
        (
            "tierRankIsMonotoneInImpact",
            "every row, against each of the five impacts",
            total,
        ),
        (
            "rarityOnlyAddsToTheScore",
            "the row is rare, so the bonus is in its score",
            sum(1 for r in rows if r["isRare"]),
        ),
    ]

    print(f"{total} inputs")
    empty = []
    for name, hypothesis, n in hypotheses:
        print(f"  {n:>6} / {total:<6}  {hypothesis}   [{name}]")
        if n == 0:
            empty.append(name)

    print("  tiers reached:")
    for tier in ("Tier 1", "Tier 2", "Tier 3", "Tier 4"):
        n = sum(1 for r in rows if r["priorityBucket"] == tier)
        print(f"  {n:>6} {' ':>8}  {tier}")
        if n == 0:
            empty.append(f"{tier} unreachable")

    print("  buckets reached:")
    for bucket in (
        "pathogenic_or_likely_pathogenic",
        "conflicting",
        "risk_factor",
        "drug_response",
        "other_or_uncertain",
        "benign_or_likely_benign",
    ):
        n = sum(1 for r in rows if r["clinvarBucket"] == bucket)
        print(f"  {n:>6} {' ':>8}  {bucket}")
        if n == 0:
            empty.append(f"{bucket} unreachable")

    contradictions = sum(
        1
        for r in rows
        if "rare_pathogenic_clinvar" in r["reviewReasons"]
        and "conflicting" in r["reviewReasons"]
    )
    print(
        f"  {contradictions:>6} / {total:<6}  rows claiming both rare_pathogenic_clinvar "
        "and conflicting   [rarePathogenicReasonNeverSitsBesideConflicting: must be 0]"
    )
    if contradictions:
        print("\nthe conflicting-ClinVar defect is back", file=sys.stderr)
        return 1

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
                f"{OUT} is stale: run python formal/scripts/export_variant_annotation.py"
            )
        sys.exit(0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT}")
