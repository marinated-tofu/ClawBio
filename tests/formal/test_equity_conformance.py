"""Check equity-scorer against the Lean model of its HEIM scoring layer.

formal/lean/ClawBio/Equity/ holds a Lean 4 mirror of
`compute_representation_index`, `compute_heterozygosity_balance`,
`compute_fst_coverage`, `compute_geographic_spread` and the composite in
`compute_heim_score`. `Rules.lean` proves fourteen rules over every one of
the 1584 inputs in that space with the kernel alone. Six of the fourteen were
findings first: they are stated as rules because the Python was fixed, and
each also has a test against the real code in
`skills/equity-scorer/tests/test_equity_properties.py`.

This test replays every one of those 1584 inputs through the real
`compute_heim_score` and requires the Python's floats to agree with the
model's integers. A mismatch means the model and the implementation have
drifted, which is the usual way a verification effort quietly stops meaning
anything. See formal/README.md.

The model works in integers because Lean has no decidable equality on `Float`
that `decide` can use: the four components are in ten-thousandths of their
0-1 range, the score in hundredths of a point of its 0-100 range. The
tolerances below are half a unit of each scale plus the rounding
`compute_heim_score` itself applies (three decimals on a component, one on the
score). NaN is modelled as a missing value; infinity, a heterozygosity above 0.5 and a
negative count have no integer counterpart and are not covered here. They are
covered by the Hypothesis properties in
skills/equity-scorer/tests/test_equity_properties.py. A cohort with no samples
is covered: the model answers None for its score, and the Python refuses it,
which this test checks.
"""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "equity-scorer" / "equity_scorer.py"
EXPECTED = ROOT / "formal" / "equity" / "expected.generated.json"

_spec = importlib.util.spec_from_file_location("equity_scorer_formal", SKILL)
equity = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(equity)

ROWS = json.loads(EXPECTED.read_text())

UNIT = 10_000.0   # one component unit: a ten-thousandth of the 0-1 range
POINT = 100.0     # one score unit: a hundredth of a point of the 0-100 range

# Half a model unit, plus the rounding compute_heim_score applies itself.
COMPONENT_TOL = 0.5 / UNIT + 0.0005
SCORE_TOL = 0.5 / POINT + 0.05


def ids() -> list[str]:
    return [
        "%s|%s|h%d|f%d|w%s"
        % (
            "+".join("%s:%d" % (p, n) for p, n in row["cohort"]) or "empty",
            row["pattern"],
            max((h for h in row["het"] if h is not None), default=-1),
            row["fstComputed"],
            "".join(str(w) for w in row["weights"]),
        )
        for row in ROWS
    ]


def call(row: dict) -> dict:
    pop_counts = {label: count for label, count in row["cohort"]}
    het_values = {
        label: (float("nan") if h is None else h / UNIT)
        for (label, _), h in zip(row["cohort"], row["het"])
    }
    weights = tuple(w / POINT for w in row["weights"])
    return equity.compute_heim_score(
        pop_counts, het_values, row["fstComputed"], weights
    )


def test_every_input_is_covered():
    assert len(ROWS) == 1584


@pytest.mark.parametrize("row", ROWS, ids=ids())
def test_matches_model(row):
    if row["score"] is None:
        # The model answers None only for a cohort with no samples, which
        # compute_heim_score refuses rather than scoring.
        with pytest.raises(ValueError, match="at least one sample"):
            call(row)
        return

    result = call(row)
    got = result["components"]

    for key, field in (
        ("representation_index", "representationIndex"),
        ("heterozygosity_balance", "heterozygosityBalance"),
        ("fst_coverage", "fstCoverage"),
        ("geographic_spread", "geographicSpread"),
    ):
        expected = row[field]
        if expected is None:
            assert got[key] is None, key
        else:
            assert got[key] is not None, key
            assert math.isclose(
                got[key], expected / UNIT, abs_tol=COMPONENT_TOL
            ), key

    assert result["n_populations"] == row["populations"]
    assert result["n_populations_measured"] == row["populationsMeasured"]
    assert math.isclose(
        result["heim_score"], row["score"] / POINT, abs_tol=SCORE_TOL
    ), "heim_score"
    assert result["rating"] == row["rating"]
