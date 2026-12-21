"""Check gwas-prs against the Lean model of its scoring core.

formal/lean/ClawBio/Prs/ holds a Lean mirror of `compute_allele_dosage`, the
weighted sum in `calculate_prs`, and `_assign_risk_category`.
`ClawBio/Prs/Rules.lean` proves the rules that core must keep, and
`ClawBio/Prs/Json.lean` writes every input in the model's space, with the
model's answer, to formal/prs/expected.generated.json.

This test replays every one of those rows through the real Python and requires
identical output. It needs no Lean, so CI runs it on every PR; the proofs run
in their own job. A mismatch means the model and the implementation have
drifted apart, and whichever is wrong, the pair can no longer be trusted. See
formal/README.md.

The model is `Int` in micro-units (1e-6) and the Python is `float`, so scores
are compared to within half a micro-unit rather than exactly; that tolerance
is the whole of the difference the integer model abstracts away.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "gwas-prs"))

import gwas_prs as prs  # noqa: E402

EXPECTED = ROOT / "formal" / "prs" / "expected.generated.json"

TABLE = json.loads(EXPECTED.read_text())
SCALE = 10 ** TABLE["scale_exponent"]
# Half a micro-unit: the model's resolution, so anything the model can express
# is distinguished and nothing but float noise is let through.
TOL = 0.5 / SCALE

# The model's abstract alleles, spelled as the characters the real parsers
# produce. Kept in step with `alleleChar` in ClawBio/Prs/Score.lean.
EFFECT_ALLELE = "A"
OTHER_ALLELE = "G"

VARIANTS = TABLE["variants"]
SCORINGS = TABLE["scorings"]
PERCENTILES = TABLE["percentiles"]


def test_table_is_the_whole_input_space():
    """The committed table is the space the Lean theorems quantify over.

    231 variants (11 weights x 21 genotypes), 216 scorings (6 pool variants
    cubed) and 12 percentiles, matching `inputCount`, `scoringCount` and
    `percentileCount` in ClawBio/Prs/Rules.lean. A table that shrank would
    make every conformance claim below weaker without failing.
    """
    assert len(VARIANTS) == 231
    assert len(SCORINGS) == 216
    assert len(PERCENTILES) == 12
    assert len({v["genotype"] for v in VARIANTS}) == 21


# --- compute_allele_dosage ------------------------------------------------


def present_rows():
    return [v for v in VARIANTS if v["spelling"] is not None]


@pytest.mark.parametrize("row", present_rows(), ids=lambda r: f"{r['genotype']}@{r['weight_units']}")
def test_dosage_matches_model(row):
    """Both orientations of every genotype spelling agree with the model."""
    assert prs.compute_allele_dosage(row["spelling"], EFFECT_ALLELE) == row["dosage"]
    assert prs.compute_allele_dosage(row["spelling"], OTHER_ALLELE) == row["flipped_dosage"]


def test_absent_rows_are_absent():
    """The model's `absent` genotype is the rsID missing from the file."""
    absent = [v for v in VARIANTS if v["spelling"] is None]
    # One row per modelled weight: 0, 1 micro-unit, -0.25, and the demo
    # panel's eight.
    assert len(absent) == 11
    for row in absent:
        assert row["genotype"] == "absent"
        assert row["scored"] is False
        assert row["dosage"] == 0
        assert row["contribution_units"] == 0


def one_variant_prs(row):
    sv = [{
        "rsid": "rs1",
        "effect_allele": EFFECT_ALLELE,
        "effect_weight": row["weight_units"] / SCALE,
    }]
    genotypes = {} if row["spelling"] is None else {"rs1": row["spelling"]}
    return prs.calculate_prs(genotypes, sv)


@pytest.mark.parametrize("row", VARIANTS, ids=lambda r: f"{r['genotype']}@{r['weight_units']}")
def test_single_variant_contribution_matches_model(row):
    """`calculate_prs` agrees with the model on one variant: the contribution,
    whether it was scored, and the dosage it recorded."""
    out = one_variant_prs(row)
    assert out["raw_score"] == pytest.approx(row["contribution_units"] / SCALE, abs=TOL)
    detail = out["per_variant"][0]
    assert (detail["status"] == "scored") is row["scored"]
    assert detail["dosage"] == (row["dosage"] if row["scored"] else None)
    assert out["variants_used"] == (1 if row["scored"] else 0)


# --- calculate_prs over a whole scoring ------------------------------------


def build_scoring(row):
    """A genotype dict and a scoring-variant list for one modelled scoring."""
    scoring_variants = []
    genotypes = {}
    for i, v in enumerate(row["variants"]):
        rsid = f"rs{i}"
        scoring_variants.append({
            "rsid": rsid,
            "effect_allele": EFFECT_ALLELE,
            "effect_weight": v["weight_units"] / SCALE,
        })
        if v["spelling"] is not None:
            genotypes[rsid] = v["spelling"]
    return genotypes, scoring_variants


@pytest.mark.parametrize("i", range(len(SCORINGS)))
def test_score_matches_model(i):
    """Raw score, variants_used and variants_missing agree with the model."""
    row = SCORINGS[i]
    genotypes, scoring_variants = build_scoring(row)
    out = prs.calculate_prs(genotypes, scoring_variants)
    assert out["raw_score"] == pytest.approx(row["score_units"] / SCALE, abs=TOL)
    assert out["variants_used"] == row["variants_used"]
    assert out["variants_missing"] == row["variants_missing"]
    assert out["variants_total"] == len(row["variants"])


@pytest.mark.parametrize("i", range(len(SCORINGS)))
def test_score_is_order_independent(i):
    """`scoreOrderIndependent` in Rules.lean, against the real Python.

    Proved in Lean for every permutation of every list, over `Int`. Over
    `float` it can only be true to within rounding, so the comparison carries
    the same half-micro-unit tolerance as the rest of the file.
    """
    row = SCORINGS[i]
    genotypes, scoring_variants = build_scoring(row)
    forward = prs.calculate_prs(genotypes, scoring_variants)["raw_score"]
    backward = prs.calculate_prs(genotypes, list(reversed(scoring_variants)))["raw_score"]
    assert backward == pytest.approx(row["reversed_score_units"] / SCALE, abs=TOL)
    assert forward == pytest.approx(backward, abs=TOL)


# --- _assign_risk_category -------------------------------------------------


@pytest.mark.parametrize("row", PERCENTILES, ids=lambda r: str(r["percentile_tenths"]))
def test_risk_band_matches_model(row):
    """Every modelled percentile lands in the band the model says."""
    pct = row["percentile_tenths"] / 10
    assert prs._assign_risk_category(pct) == row["band"]


def test_risk_bands_are_monotone_in_the_percentile():
    """`bandMonotone` in Rules.lean, restated against the Python.

    Proved in Lean for every integer percentile in tenths; checked here at
    every tenth of the reported scale.
    """
    order = {"Low": 0, "Average": 1, "Elevated": 2, "High": 3}
    ranks = [order[prs._assign_risk_category(p / 10)] for p in range(0, 1001)]
    assert ranks == sorted(ranks)


def test_cutoffs_land_on_the_lower_band():
    """`cutoffsLandOnTheLowerBand`: 25.0 is Low and 95.0 is Elevated.

    `_assign_risk_category` tests `percentile <= threshold`, so each cutoff
    belongs to the band below it. This is the documented side, and a report
    that moved 95.0 into "High" would be changing a clinical threshold.
    """
    assert prs._assign_risk_category(25.0) == "Low"
    assert prs._assign_risk_category(25.1) == "Average"
    assert prs._assign_risk_category(75.0) == "Average"
    assert prs._assign_risk_category(75.1) == "Elevated"
    assert prs._assign_risk_category(95.0) == "Elevated"
    assert prs._assign_risk_category(95.1) == "High"


def test_generated_constants_match_the_python():
    """The Lean constants were exported, not retyped.

    formal/scripts/export_prs.py writes ClawBio/Prs/Generated.lean from
    RISK_CATEGORIES and the bundled demo panel; `--check` in CI fails if the
    committed file is stale. This asserts the half of it the table exposes:
    the model's weights are the demo panel's weights, exactly representable in
    micro-units.
    """
    panel = prs.parse_scoring_file(prs.curated_panel_path("CLAWBIO-T2D-8"))
    panel_units = {round(v["effect_weight"] * SCALE) for v in panel}
    modelled = {v["weight_units"] for v in VARIANTS}
    assert panel_units <= modelled
    for v in panel:
        assert abs(v["effect_weight"] * SCALE - round(v["effect_weight"] * SCALE)) < 1e-6
