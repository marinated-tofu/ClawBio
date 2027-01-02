"""Check ancestry-risk-profiler's gating layer against the Lean model of it.

formal/lean/ClawBio/AncestryGate/ holds a Lean mirror of the coverage gate in
`infer_ancestry`, of `confidence_band`, and of the abstention in
`_get_risks_with_confidence_gating`. Rules.lean proves the rules the mirror
keeps, and formal/ancestry-risk-profiler/expected.generated.json carries every
input of the two modelled spaces with the answer expected for it.

The file is written by formal/scripts/export_ancestry_risk_profiler.py, which
finds the gate, the band boundaries and the abstention cutoff by running the
shipped code over a grid, and is checked against the Lean model by `lake env lean
--run ../scripts/ancestry_risk_profiler_table.lean --check`. This test replays
every row against the real functions, comparing every field of the answer. It
needs no Lean, so CI runs it on every PR. See formal/README.md.

How each row is replayed, and what is restated rather than run:

* the coverage gate goes through the real `infer_ancestry`, on a panel of the
  row's number of ancestry-informative markers;
* the band goes through the real `confidence_band`, on the row's gap in
  hundredths handed over as the exact decimal it stands for;
* the scoring goes through the real `_get_risks_with_confidence_gating`, on a
  result carrying the row's band and top posterior;
* the two lines that pick the top two log-likelihoods
  (`sorted(..., reverse=True)` and `sorted_ll[0] - sorted_ll[1]`) are restated
  here, because `infer_ancestry` computes the likelihoods itself and there is no
  seam to inject them; the band they feed is the real function.

The ancestry estimation itself — the per-marker likelihood, the softmax and the
Wright Fst — is outside the model; see the Lean module header.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "ancestry-risk-profiler" / "ancestry_risk_profiler.py"
EXPECTED = ROOT / "formal" / "ancestry-risk-profiler" / "expected.generated.json"

GAP_SCALE = 100
POSTERIOR_SCALE = 10_000

AIM_ROW = {"ref": "A", "alt": "G", "AFR": 0.9, "AMR": 0.1, "EAS": 0.1, "EUR": 0.1,
           "SAS": 0.1}


def load():
    """The skill's module, imported once per process under its own name.

    Registering a freshly built module under the real name replaces one the
    skill's own tests may already have bound, which leaves two live copies
    and has them read constants from one while calling functions closed over
    the other. That is what broke three of snp-phewas's tests.
    """
    if str(MODULE_PATH.parent) not in sys.path:
        sys.path.insert(0, str(MODULE_PATH.parent))
    return importlib.import_module("ancestry_risk_profiler")


M = load()
ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
GATE_ROWS = [r for r in ROWS if r["space"] == "gate"]
LIKELIHOOD_ROWS = [r for r in ROWS if r["space"] == "likelihoods"]


def panel_of(n: int) -> tuple[dict, dict]:
    return ({f"rs{i}": dict(AIM_ROW) for i in range(n)},
            {f"rs{i}": "AG" for i in range(n)})


def gap_float(hundredths: int) -> float:
    return float(Decimal(hundredths) / GAP_SCALE)


def posterior_float(ten_thousandths: int) -> float:
    return float(Decimal(ten_thousandths) / POSTERIOR_SCALE)


def scoring_of(confidence: str, posterior_ten_thousandths: int, overridden: bool
               ) -> tuple[str, bool]:
    """The real `_get_risks_with_confidence_gating`, as (scoring, carries a note)."""
    result = {
        "inferred_ancestry": "EUR",
        "confidence": confidence,
        "overridden": overridden,
        "posterior": {"EUR": posterior_float(posterior_ten_thousandths)},
    }
    risks, note = M._get_risks_with_confidence_gating({}, result, {"associations": []})
    if note is None:
        return "scored", False
    if "not performed" in note:
        assert risks == [], "an abstention must score nothing at all"
        return "abstained", True
    return "scored_with_caveat", True


def test_the_table_covers_every_space():
    assert len(GATE_ROWS) == 480
    assert len(LIKELIHOOD_ROWS) == 1024
    assert len(ROWS) == 1504


def test_the_probe_panel_row_is_ancestry_informative():
    """The coverage replay only means something if its markers clear the Fst floor."""
    assert M.is_aim(AIM_ROW)


@pytest.mark.parametrize(
    "row", GATE_ROWS,
    ids=lambda r: f"{int(r['override'])}-{r['hits']}-{r['gap_hundredths']}-{r['top_posterior_ten_thousandths']}",
)
def test_every_gate_input_lands_where_the_table_expects(row):
    panel, genotypes = panel_of(row["hits"])
    if row["override"]:
        result = M.infer_ancestry(genotypes, panel, ancestry_override="EUR")
        assert result["confidence"] == "user-supplied"
        assert result["aisnp_coverage"] == 0
        assert result["overridden"] is True
        assert row["outcome"] == "decided"
        assert row["confidence"] == "user-supplied"
        assert row["coverage"] == 0
        scoring, note = scoring_of("low", row["top_posterior_ten_thousandths"],
                                   overridden=True)
        assert (scoring, note) == (row["scoring"], row["note"])
        return

    try:
        result = M.infer_ancestry(genotypes, panel)
    except M.InsufficientCoverageError:
        assert row["outcome"] == "refused"
        assert row["confidence"] is None
        assert row["coverage"] is None
        assert row["scoring"] is None
        assert row["note"] is False
        return

    assert row["outcome"] == "decided"
    assert result["aisnp_coverage"] == row["hits"] == row["coverage"]
    band = M.confidence_band(gap_float(row["gap_hundredths"]))
    assert band == row["confidence"]
    scoring, note = scoring_of(band, row["top_posterior_ten_thousandths"],
                               overridden=False)
    assert (scoring, note) == (row["scoring"], row["note"])


@pytest.mark.parametrize("row", LIKELIHOOD_ROWS,
                         ids=lambda r: str(r["log_likelihood_hundredths"]))
def test_every_likelihood_tuple_earns_the_band_the_table_expects(row):
    lls = row["log_likelihood_hundredths"]
    assert len(lls) == len(row["populations"]) == 5
    ordered = sorted(lls, reverse=True)
    assert ordered[0] == row["top_hundredths"]
    assert ordered[1] == row["second_hundredths"]
    gap = ordered[0] - ordered[1]
    assert gap == row["gap_hundredths"]
    assert M.confidence_band(gap_float(gap)) == row["band"]


def test_a_gap_at_each_boundary_lands_on_the_documented_side():
    """SKILL.md: low is `LL gap < 15 units`, high is above 50, so both boundaries
    are medium. The shipped code used to read `elif gap > 15` and put 15 in the
    low band; see formal/invariants/ancestry-risk-profiler.json entry 05."""
    assert M.confidence_band(14.99) == "low"
    assert M.confidence_band(15.0) == "medium"
    assert M.confidence_band(50.0) == "medium"
    assert M.confidence_band(50.01) == "high"
