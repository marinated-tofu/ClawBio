"""Known-answer and property tests for prs-applicability-gate.

Expected decisions follow from definitions outside the code: the null value of each effect measure, what a
subset count can be, and which weight types the PGS Catalog reports as ratios. Each docstring names its source.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("prs_gate_ka", SKILL / "prs_applicability_gate.py")
gate = importlib.util.module_from_spec(_spec)
sys.modules["prs_gate_ka"] = gate
_spec.loader.exec_module(gate)
CFG = gate.load_config()


def base() -> dict:
    """A hand-written input in which every rule has explicit passing evidence."""
    return {
        "schema": "prs-applicability-gate.input.v2",
        "candidate": {"pgs_id": "PGS_SYNTHETIC", "sex_specific": None},
        "score_file": {"weight_type": "beta", "ratio_weight_type": False, "unsupported_features": [],
                       "variants_interactions": 0, "n_parse_problems": 0},
        "genotype": {"build": "GRCh38", "build_evidence": {"method": "header"}},
        "person": {"sex": "female"},
        "harmonisation": {"n_variants": 100, "n_matched": 95, "n_located": 97, "allele_mismatch_fraction": 0.0,
                          "weight_loss_by_status": {"missing": 0.03}},
        "scoreability": {"r": 0.97, "method": "reference_panel_correlation"},
        "placement": {"status": "RESOLVED", "placement": "EUR", "n_sites_used": 5000, "placement_stability": 1.0,
                      "detail": "x"},
        "catalog_metadata": {"status": "resolved", "detail": "x"},
        "evaluation": {"units": [{"code": "EUR", "pooled": False, "n": 1000, "percent_male": 50.0,
                                  "metrics": [{"name": "OR", "ci_lower": 1.2, "ci_upper": 1.4, "null": 1.0}]}]},
        "reference_distribution": {"available": True, "reference_group": "EUR", "reference_n": 500,
                                   "n_intersection": 95, "reference_sensitive": False},
    }


def decide(**blocks) -> dict:
    gi = base()
    for name, fields in blocks.items():
        gi[name] = {**gi[name], **fields}
    return gate.evaluate(gi, CFG)


def with_metric(**metric) -> dict:
    gi = base()
    gi["evaluation"]["units"][0]["metrics"] = [metric]
    return gate.evaluate(gi, CFG)


def test_hand_written_base_is_supported_and_never_gives_absolute_risk():
    d = decide()
    assert d["status"] == "SUPPORTED"
    assert d["allowed_claims"] == {"raw_score": True, "standardized_score": True, "percentile": True,
                                   "absolute_risk": False}


@pytest.mark.parametrize("name,lo,hi,wrong_null", [
    ("AUROC", 0.42, 0.55, 0.0), ("C-index", 0.45, 0.52, 0.0), ("OR", 0.90, 1.10, 0.0),
    ("HR", 0.95, 1.05, 0.0), ("RR", 0.8, 1.2, 0.5), ("Odds Ratio", 0.9, 1.1, 0), ("beta", -0.2, 0.2, -1.0)])
def test_a_wrong_null_value_cannot_turn_no_association_into_support(name, lo, hi, wrong_null):
    """No association is 1 for a ratio, 0.5 for AUROC and the C-index (chance ranking) and 0 for beta, by
    definition. Each interval here contains that value, so none shows association."""
    d = with_metric(name=name, ci_lower=lo, ci_upper=hi, null=wrong_null)
    assert d["status"] == "RAW_ONLY"
    assert "EVALUATION_NOT_INFORMATIVE" in d["reason_codes"]


@pytest.mark.parametrize("name,lo,hi,null", [("AUROC", 0.58, 0.62, 0.5), ("HR", 1.1, 1.3, 1), ("beta", 0.1, 0.2, 0)])
def test_correct_null_values_still_count(name, lo, hi, null):
    """Same definitions, intervals wholly above the null."""
    assert with_metric(name=name, ci_lower=lo, ci_upper=hi, null=null)["status"] == "SUPPORTED"


@pytest.mark.parametrize("counts", [
    {"n_variants": 100, "n_located": 120, "n_matched": 95}, {"n_variants": 100, "n_located": 50, "n_matched": 95},
    {"n_variants": 0, "n_located": 0, "n_matched": 0, "allele_mismatch_fraction": None},
    {"n_variants": True, "n_located": True, "n_matched": True}])
def test_impossible_variant_counts_abstain(counts):
    """matched is a subset of located, which is a subset of the score's variants; a score has at least one."""
    d = decide(harmonisation=counts)
    assert d["status"] == "ABSTAIN" and d["reason_codes"] == ["INVALID_GATE_INPUT"]


def test_nothing_matched_abstains_whatever_r_is_claimed():
    """A score summed over zero variants is 0 for everyone, so it cannot correlate with anything."""
    d = decide(harmonisation={"n_matched": 0, "n_located": 0, "allele_mismatch_fraction": None})
    assert d["status"] == "ABSTAIN"
    assert not d["allowed_claims"]["raw_score"]


def test_reference_scored_on_more_variants_than_were_matched_is_not_the_same_score():
    """The reference must be scored on the person's matched variants (SKILL.md G11); 95 matched, 100 used."""
    d = decide(reference_distribution={"n_intersection": 100})
    assert d["status"] == "RAW_ONLY" and "REFERENCE_DISTRIBUTION_UNAVAILABLE" in d["reason_codes"]


@pytest.mark.parametrize("weight_type", ["OR", "HR", "odds ratio", "Hazard Ratio"])
def test_ratio_weight_type_contradicting_its_flag_is_pointed_out(weight_type):
    """Summing dosage * odds ratio is not an additive score: OR 1.0 (no effect) would add 1 per allele. The flag
    decides (it may mean the builder found logged values), but the reader must see the contradiction."""
    d = decide(score_file={"weight_type": weight_type, "ratio_weight_type": False})
    g2 = next(r for r in d["rule_trace"] if r["rule"] == "G2")
    assert "names a ratio" in g2["detail"]


@pytest.mark.parametrize("weight_type", ["beta", "log(OR)", "log(HR)", "NR", None])
def test_log_scale_weight_types_pass(weight_type):
    """The logarithm of a ratio is additive."""
    assert decide(score_file={"weight_type": weight_type})["status"] == "SUPPORTED"


def test_unreported_sex_specificity_is_not_read_as_not_sex_specific():
    """SKILL.md: unknown never passes. null says "applies to both"; an absent field says nothing."""
    gi = base()
    del gi["candidate"]["sex_specific"]
    d = gate.evaluate(gi, CFG)
    assert d["status"] == "ABSTAIN" and "sex_specific" in d["primary_reason"]["detail"]


@pytest.mark.parametrize("content", [
    [{"pgs_id": "PGS000013", "raw_score": 1.0, "percentile": 80}], {"scores": [{"pgs_id": "X", "percentile": 80}]}])
def test_a_scoring_result_is_told_apart_from_a_failed_gate(tmp_path, content):
    """A gwas-prs result carries none of the gate's evidence, so the reader is told which skill reads it."""
    f = tmp_path / "prs_results.json"
    f.write_text(json.dumps(content))
    assert gate.main(["--input", str(f), "--output", str(tmp_path / "o")]) == 0
    assert "prs-abstain" in (tmp_path / "o" / "report.md").read_text()


SPOILERS = {
    "build": ("genotype", {"build": "hg19"}), "r": ("scoreability", {"r": 0.899}),
    "r_null": ("scoreability", {"r": None}), "ratio": ("score_file", {"ratio_weight_type": True}),
    "mismatch": ("harmonisation", {"allele_mismatch_fraction": 0.051}),
    "admixed": ("placement", {"status": "INTERMEDIATE", "placement": None}), "sites": ("placement", {"n_sites_used": 199}),
    "metadata": ("catalog_metadata", {"status": "contradictory"}), "no_eval": ("evaluation", {"units": []}),
    "sensitive": ("reference_distribution", {"reference_sensitive": True}), "male_score": ("candidate", {"sex_specific": "male"})}
RANK = {"SUPPORTED": 0, "RAW_ONLY": 1, "ABSTAIN": 2}


@settings(deadline=None)
@given(chosen=st.lists(st.sampled_from(sorted(SPOILERS)), unique=True, max_size=6), extra=st.sampled_from(sorted(SPOILERS)))
def test_adding_a_problem_never_relaxes_the_decision(chosen, extra):
    gi = base()
    for key in chosen:
        block, fields = SPOILERS[key]
        gi[block] = {**gi[block], **fields}
    before = gate.evaluate(copy.deepcopy(gi), CFG)
    block, fields = SPOILERS[extra]
    gi[block] = {**gi[block], **fields}
    after = gate.evaluate(gi, CFG)
    assert RANK[after["status"]] >= RANK[before["status"]]
    assert after["status"] != "SUPPORTED"
    assert after["allowed_claims"]["absolute_risk"] is False
