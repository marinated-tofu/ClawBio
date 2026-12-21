"""Export crispr-screen-triage's triage thresholds to Lean for formal/lean.

ClawBio/Crispr/Thresholds.lean is generated, so a change to a weight or a
cutoff in the skill reaches the proofs without being retyped. The constants
are literals inside `_priority` and `triage_genes` rather than module-level
names, so they are read out of the parsed source rather than imported.

The Lean model works on integers (see Triage.lean for the scales), so this
script also converts the weights into the model's integer coefficients and
fails if a weight stops being representable there. That is deliberate: a new
weight of, say, 0.555 would make the millionths scale too coarse, and the
right response is a loud failure rather than a silently rounded proof.

Usage: python formal/scripts/export_crispr.py [--check]
"""

from __future__ import annotations

import ast
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "crispr-screen-triage" / "crispr_screen_triage.py"
OUT = ROOT / "formal" / "lean" / "ClawBio" / "Crispr" / "Thresholds.lean"

# The model's scales, as Triage.lean documents them.
LFC_UNIT = Fraction(1, 1000)  # guide log2 fold change, and the annotations
MEDIAN_UNIT = Fraction(1, 2000)  # the median is carried doubled: half-thousandths
SCORE_UNIT = Fraction(1, 1000000)  # the triage score, in millionths


def _const(node: ast.expr) -> float:
    """A float literal, allowing for a unary minus."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_const(node.operand)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    raise SystemExit(f"not a numeric literal: {ast.dump(node)}")


def _func(tree: ast.Module, name: str) -> ast.FunctionDef:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise SystemExit(f"{SKILL.name}: no function {name}")


def comparisons(fn: ast.AST) -> dict[tuple[str, str], list[float]]:
    """Every `<name> <op> <literal>` comparison inside `fn`, in source order."""
    out: dict[tuple[str, str], list[float]] = {}
    for node in ast.walk(fn):
        if not isinstance(node, ast.Compare) or not isinstance(node.left, ast.Name):
            continue
        if len(node.ops) != 1:
            raise SystemExit(f"chained comparison on {node.left.id}, not expected here")
        key = (node.left.id, type(node.ops[0]).__name__)
        out.setdefault(key, []).append(_const(node.comparators[0]))
    return out


def weights(fn: ast.AST) -> dict[str, float]:
    """`0.55 * depletion + ...`: the coefficient of each named term."""
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "score" for t in node.targets
        ):
            found: dict[str, float] = {}
            for sub in ast.walk(node.value):
                if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.Mult):
                    if isinstance(sub.left, ast.Constant) and isinstance(sub.right, ast.Name):
                        found[sub.right.id] = _const(sub.left)
                    elif isinstance(sub.right, ast.Constant) and isinstance(sub.left, ast.Name):
                        found[sub.left.id] = _const(sub.right)
            if found:
                return found
    raise SystemExit(f"{SKILL.name}: no `score = ...` weighted sum found")


def labels(fn: ast.AST) -> set[str]:
    return {
        n.value
        for n in ast.walk(fn)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }


def low_count_threshold(fn: ast.AST) -> float:
    """`control + treated < 100`: the low-coverage read-count cutoff."""
    for node in ast.walk(fn):
        if (
            isinstance(node, ast.Compare)
            and isinstance(node.left, ast.BinOp)
            and isinstance(node.left.op, ast.Add)
            and len(node.ops) == 1
            and isinstance(node.ops[0], ast.Lt)
        ):
            return _const(node.comparators[0])
    raise SystemExit(f"{SKILL.name}: no low-count comparison found")


def coefficient(weight: float, unit: Fraction, name: str) -> int:
    """A weight, in millionths of a score point per unit of its input."""
    exact = Fraction(str(weight)) * unit / SCORE_UNIT
    if exact.denominator != 1:
        raise SystemExit(
            f"weight {weight} on {name} is not a whole number of millionths "
            f"({exact}); Triage.lean's integer scale would have to change"
        )
    return int(exact)


def scaled(value: float, unit: Fraction, name: str) -> int:
    exact = Fraction(str(value)) / unit
    if exact.denominator != 1:
        raise SystemExit(f"{name} = {value} is not a whole number of {unit} units")
    return int(exact)


def render() -> str:
    tree = ast.parse(SKILL.read_text())
    cmp_priority = comparisons(_func(tree, "_priority"))
    w = weights(_func(tree, "triage_genes"))
    found_labels = labels(_func(tree, "_priority"))
    low_count = low_count_threshold(_func(tree, "triage_genes"))

    expected_labels = {"high", "medium", "watch"}
    if found_labels != expected_labels:
        raise SystemExit(f"_priority returns {sorted(found_labels)}, not {sorted(expected_labels)}")
    if set(w) != {"depletion", "druggability", "essentiality"}:
        raise SystemExit(f"score is a sum over {sorted(w)}, not the three expected terms")

    # `score >= 1.35` (high) and `score >= 0.75` (medium) are both GtE on
    # `score`, so they are told apart by value rather than by name.
    cutoffs = sorted(set(cmp_priority.get(("score", "GtE"), [])))
    if len(cutoffs) != 2:
        raise SystemExit(f"expected two score cutoffs in _priority, found {cutoffs}")
    medium_score, high_score = cutoffs
    median_cuts = set(cmp_priority.get(("median_log2fc", "LtE"), []))
    if len(median_cuts) != 1:
        raise SystemExit(f"expected one median cutoff in _priority, found {median_cuts}")
    (median_cut,) = median_cuts

    lines = [
        "-- Generated by formal/scripts/export_crispr.py from",
        "-- skills/crispr-screen-triage/crispr_screen_triage.py. Do not edit.",
        "--",
        "-- Units, as ClawBio/Crispr/Triage.lean documents them:",
        "--   log2 fold changes and the two annotations are in thousandths;",
        "--   the median is carried doubled, so in half-thousandths;",
        "--   the triage score is in millionths.",
        "",
        "namespace ClawBio.Crispr",
        "",
        f"/-- `score >= {high_score}`, the high-priority score cutoff. -/",
        f"def highScore : Int := {scaled(high_score, SCORE_UNIT, 'high score cutoff')}",
        "",
        f"/-- `score >= {medium_score}`, the medium-priority score cutoff. -/",
        f"def mediumScore : Int := {scaled(medium_score, SCORE_UNIT, 'medium score cutoff')}",
        "",
        f"/-- `median_log2fc <= {median_cut}`, doubled. High priority needs this",
        "    as well as the score. -/",
        f"def highMedian2 : Int := {scaled(median_cut, MEDIAN_UNIT, 'median cutoff')}",
        "",
        "/-- The score weights, as millionths of a score point per unit of each",
        "    term. The depletion term is per half-thousandth, the annotations per",
        "    thousandth. -/",
        f"def depletionCoeff : Int := {coefficient(w['depletion'], MEDIAN_UNIT, 'depletion')}",
        f"def druggabilityCoeff : Int := {coefficient(w['druggability'], LFC_UNIT, 'druggability')}",
        f"def essentialityCoeff : Int := {coefficient(w['essentiality'], LFC_UNIT, 'essentiality')}",
        "",
        f"/-- `control + treatment < {low_count:g}` flags a guide as low coverage.",
        "    Recorded because `_priority` does not consult it; see Findings.lean. -/",
        f"def lowCountReads : Int := {scaled(low_count, Fraction(1), 'low-count cutoff')}",
        "",
        "end ClawBio.Crispr",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = render()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit(f"{OUT} is stale: run python formal/scripts/export_crispr.py")
        sys.exit(0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {OUT}")
