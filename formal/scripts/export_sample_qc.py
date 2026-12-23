"""Export sample-qc-triage's triage thresholds to Lean for the proofs in formal/lean.

ClawBio/SampleQc/Thresholds.lean is generated, so a threshold changed in the
skill reaches the proofs without being retyped. The thresholds are inline
literals inside `analyze_records` rather than named constants, so this script
reads them out of the function's AST: every comparison whose left-hand side is
a metric read (`float(row["mapped_pct"])`) or the read-depth `z_like`, in
source order.

The expected shape of that list is pinned below. A changed threshold *value*
flows through to Lean. A changed comparison *direction*, a reordered test or a
new metric makes this script fail loudly rather than silently emit constants
that no longer describe the code.

Usage: python formal/scripts/export_sample_qc.py [--check]
"""

from __future__ import annotations

import ast
import importlib.util
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "skills" / "sample-qc-triage" / "sample_qc_triage.py"
OUT = ROOT / "formal" / "lean" / "ClawBio" / "SampleQc" / "Thresholds.lean"

# (metric, operator, Lean constant name, scale, note). Order is source order
# inside analyze_records. `scale` is what the natural unit is multiplied by to
# reach the integer the Lean model uses.
EXPECTED: list[tuple[str, str, str, int, str]] = [
    ("fingerprint_match_pct", "Lt", "fingerprintMin", 100, "identity_mismatch when fingerprint_match_pct < this"),
    ("complexity_score", "Lt", "complexityMin", 100, "low_complexity when complexity_score < this"),
    ("duplicate_pct", "Gt", "duplicateMax", 100, "low_complexity when duplicate_pct > this"),
    ("contamination_pct", "Gt", "contaminationMax", 100, "contamination when contamination_pct > this"),
    ("z_like", "Gt", "zOutlierMax", 10, "batch_shift when the read-depth MAD z-like score > this"),
    ("mapped_pct", "Lt", "mappedBatchMin", 100, "batch_shift when mapped_pct < this"),
    ("mitochondrial_pct", "Gt", "mitoMax", 100, "batch_shift when mitochondrial_pct > this"),
    ("mapped_pct", "Lt", "mappedDropMin", 100, "mapping_drop when mapped_pct < this, whatever else fired"),
]


def _metric_name(node: ast.expr) -> str | None:
    """The metric a comparison's left-hand side reads, if it reads one."""
    if isinstance(node, ast.Name):
        return node.id if node.id == "z_like" else None
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float":
        if len(node.args) == 1:
            return _metric_name(node.args[0])
        return None
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "row":
        key = node.slice
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            return key.value
    return None


def collect() -> list[tuple[str, str, float]]:
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    func = next(
        (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "analyze_records"),
        None,
    )
    if func is None:
        raise SystemExit("analyze_records not found in sample_qc_triage.py")
    found: list[tuple[str, str, float]] = []
    for node in ast.walk(func):
        if not isinstance(node, ast.Compare) or len(node.ops) != 1:
            continue
        metric = _metric_name(node.left)
        if metric is None:
            continue
        right = node.comparators[0]
        if not (isinstance(right, ast.Constant) and isinstance(right.value, (int, float))):
            continue
        found.append((metric, type(node.ops[0]).__name__, float(right.value)))
    # ast.walk is breadth-first, which is not source order; sort by position.
    positions = {}
    for node in ast.walk(func):
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            m = _metric_name(node.left)
            r = node.comparators[0]
            if m is not None and isinstance(r, ast.Constant) and isinstance(r.value, (int, float)):
                positions[(node.lineno, node.col_offset)] = (m, type(node.ops[0]).__name__, float(r.value))
    return [positions[k] for k in sorted(positions)]


# Cohort median read counts to tabulate the read-depth divisor's floor at,
# spanning a targeted panel through a deep whole genome.
FLOOR_MEDIANS = [10_000, 100_000, 1_000_000, 5_000_000, 10_000_000,
                 50_000_000, 100_000_000, 500_000_000, 1_000_000_000]


def read_depth_floors() -> list[tuple[int, int]]:
    """`_read_depth_scale`'s floor at each tabulated median, in whole reads.

    Computed with the skill's own `NORMAL_MAD_PER_SIGMA`, so the constant is
    not retyped in Lean. Truncated towards zero, which understates the real
    floor, so a Lean theorem saying a shortfall is *not* an outlier against
    this value holds a fortiori against the float the code uses.
    """
    spec = importlib.util.spec_from_file_location("sample_qc_triage_export", SRC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [(m, int(module.NORMAL_MAD_PER_SIGMA * math.sqrt(m))) for m in FLOOR_MEDIANS]


def scaled(value: float, scale: int) -> int:
    exact = value * scale
    if abs(exact - round(exact)) > 1e-9:
        raise SystemExit(f"threshold {value} is not an exact multiple of 1/{scale}")
    return round(exact)


def render() -> str:
    found = collect()
    if len(found) != len(EXPECTED):
        raise SystemExit(
            f"analyze_records has {len(found)} metric comparisons, expected {len(EXPECTED)}:\n"
            + "\n".join(map(str, found))
        )
    lines = [
        "-- Generated by formal/scripts/export_sample_qc.py from",
        "-- skills/sample-qc-triage/sample_qc_triage.py. Do not edit.",
        "--",
        "-- Every metric is an Int in hundredths of its natural unit: mapped_pct",
        "-- 80.00% is 8000, complexity_score 0.60 is 60. The read-depth MAD z-like",
        "-- score is in tenths, so 2.5 is 25. Floats would make the monotonicity",
        "-- theorems in Rules.lean about the wrong thing.",
        "",
        "namespace ClawBio.SampleQc",
        "",
    ]
    for (metric, op, value), (emetric, eop, name, scale, note) in zip(found, EXPECTED):
        if metric != emetric or op != eop:
            raise SystemExit(
                f"analyze_records changed: expected {emetric} {eop}, found {metric} {op}. "
                "The Lean model in formal/lean/ClawBio/SampleQc/ must be updated by hand."
            )
        lines.append(f"/-- {note} (`{metric} {'<' if op == 'Lt' else '>'} {value:g}`). -/")
        lines.append(f"def {name} : Int := {scaled(value, scale)}")
        lines.append("")
    pairs = ", ".join(f"({median}, {floor})" for median, floor in read_depth_floors())
    lines += [
        "/-- `(cohort median read count, the floor on the read-depth divisor)`,",
        "    in whole reads: `NORMAL_MAD_PER_SIGMA * sqrt(median)` truncated. The",
        "    median absolute deviation of a Poisson count at that depth, which is",
        "    what `_read_depth_scale` falls back to when a cohort's own deviation",
        "    is smaller. Truncation understates the real floor. -/",
        f"def readDepthFloors : List (Int × Int) :=",
        f"  [{pairs}]",
        "",
        "end ClawBio.SampleQc",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = render()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit(f"{OUT} is stale: run python formal/scripts/export_sample_qc.py")
        sys.exit(0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {OUT}")
