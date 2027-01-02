"""Check prs-applicability-gate against the Lean model of its twelve gates.

formal/lean/ClawBio/PrsGate/ holds a Lean 4 mirror of `_evaluate` and
`_finish`: twelve gates, each `pass`, `fail` or `not_applicable`, each failure
carrying an effect of ABSTAIN or RAW_ONLY and one or more reason codes, and
the worst effect deciding SUPPORTED / RAW_ONLY / ABSTAIN with the
`allowed_claims` map. `Rules.lean` proves the order and fail-closed rules over
every input of that space with Lean's kernel — plain `decide`, never
`native_decide`.

This test builds a **real gate input** for each of the model's 29,376 inputs,
runs the shipped `evaluate` against the shipped `config/calibration.yaml`, and
compares every field of the decision that the model covers: the status, the
primary reason's code and rule, the reason codes in order, all four
`allowed_claims` entries, and all twelve trace rows' outcome, effect and
codes. A mismatch means the model and the implementation have drifted. See
formal/README.md.

What the comparison deliberately leaves out, because the model does: the
`detail` and `what_would_change` sentences, `evidence_used`,
`evidence_missing`, the digests and the rendered report.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "prs-applicability-gate" / "prs_applicability_gate.py"
EXPECTED = ROOT / "formal" / "prs-applicability-gate" / "expected.generated.json"

_spec = importlib.util.spec_from_file_location("prs_applicability_gate_formal", SKILL)
gate = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = gate
_spec.loader.exec_module(gate)

_TABLE = json.loads(EXPECTED.read_text())
CODES = _TABLE["codes"]
ROWS = [dict(zip(_TABLE["fields"], row)) for row in _TABLE["rows"]]
CONFIG = gate.load_config()

#: The encoding `export_prs_applicability_gate.py` uses for the twelve rows.
OUTCOME_OF = {"P": "pass", "F": "fail", "N": "not_applicable"}
EFFECT_OF = {"A": "ABSTAIN", "R": "RAW_ONLY", "-": None}

GROUP = "EUR"
PGS_ID = "PGS000123"


def base_input() -> dict:
    """A gate input that passes every gate, which each state below perturbs."""
    return {
        "schema": gate.INPUT_SCHEMA,
        "candidate": {"pgs_id": PGS_ID, "trait": "type 2 diabetes", "sex_specific": None},
        "score_file": {"weight_type": "beta", "ratio_weight_type": False,
                       "unsupported_features": [], "variants_interactions": 0,
                       "n_parse_problems": 0},
        "genotype": {"build": "GRCh38", "build_evidence": {"method": "declared in header"}},
        "person": {"sex": "female"},
        "harmonisation": {"n_variants": 100, "n_matched": 96, "n_located": 98,
                          "allele_mismatch_fraction": 0.01, "weight_loss_by_status": {}},
        "scoreability": {"r": 0.96, "method": "reference panel"},
        "placement": {"status": "RESOLVED", "placement": GROUP, "n_sites_used": 5000,
                      "placement_stability": 0.99, "detail": "single core cloud"},
        "catalog_metadata": {"status": "resolved", "detail": "consistent"},
        "evaluation": {"units": []},
        "reference_distribution": {"available": True, "reference_group": GROUP,
                                   "reference_n": 500, "n_intersection": 96,
                                   "reference_sensitive": False,
                                   "reference_sensitive_pairs": []},
    }


def unit(metrics: list[dict], percent_male) -> dict:
    u = {"code": GROUP, "pooled": False, "n": 10_000, "metrics": metrics}
    if percent_male is not None:
        u["percent_male"] = percent_male
    return u


#: An odds ratio whose 95% CI lies entirely above the null, and one whose does
#: not: the single test G9 applies (`evaluation.require_ci_excluding_null`).
ASSOCIATED = [{"metric": "OR", "ci_lower": 1.21, "ci_upper": 1.44, "null": 1.0}]
NOT_ASSOCIATED = [{"metric": "OR", "ci_lower": 0.88, "ci_upper": 1.22, "null": 1.0}]


def build(row: dict) -> dict:
    """The model's input state as a real `prs-applicability-gate.input.v2`."""
    gi = base_input()

    # G2 -------------------------------------------------------------------
    if row["g2"] in ("unsupported", "unsupported_and_unreported"):
        gi["score_file"]["unsupported_features"] = ["haplotype terms"]
    if row["g2"] in ("unreported", "unsupported_and_unreported"):
        gi["score_file"]["ratio_weight_type"] = "unknown"   # not a boolean

    # G3 -------------------------------------------------------------------
    if not row["g3"]:
        gi["genotype"]["build"] = "hg19"                    # an unnormalised alias

    # G4 -------------------------------------------------------------------
    if row["g4"] == "none_located":
        gi["harmonisation"]["n_located"] = 0
        gi["harmonisation"]["allele_mismatch_fraction"] = None
    elif row["g4"] == "too_many_mismatches":
        gi["harmonisation"]["allele_mismatch_fraction"] = 0.2

    # G5 -------------------------------------------------------------------
    if row["g5"] == "unverified":
        gi["scoreability"]["r"] = None
    elif row["g5"] == "low_no_loss_reported":
        gi["scoreability"]["r"] = 0.5
    elif row["g5"] == "low_with_variants_missing":
        gi["scoreability"]["r"] = 0.5
        gi["harmonisation"]["weight_loss_by_status"] = {"missing": 0.4, "no_call": 0.1}

    # G6, and the person's sex that G10 reads again ------------------------
    if row["sex"] == "not_sex_specific_sex_unknown":
        gi["person"]["sex"] = None
    elif row["sex"] == "sex_matches":
        gi["candidate"]["sex_specific"] = "female"
    elif row["sex"] == "sex_mismatch":
        gi["candidate"]["sex_specific"] = "male"
    elif row["sex"] == "sex_not_provided":
        gi["candidate"]["sex_specific"] = "female"
        gi["person"]["sex"] = None

    # G7 -------------------------------------------------------------------
    if row["g7"] == "contradictory":
        gi["catalog_metadata"] = {"status": "contradictory",
                                  "detail": "variant count disagrees with the scoring file"}
    elif row["g7"] == "unavailable":
        gi["catalog_metadata"] = {"status": "unavailable", "detail": "HTTP 503"}

    # G8 -------------------------------------------------------------------
    if row["placement"] == "not_claimed":
        gi["placement"] = {"status": "INTERMEDIATE", "placement": None, "n_sites_used": 5000,
                           "placement_stability": 0.99, "detail": "between two clouds"}
    elif row["placement"] == "claimed_but_short":
        gi["placement"]["n_sites_used"] = 10          # below placement.min_sites

    # G9 and G10 -----------------------------------------------------------
    units = {
        None: [],
        "no_relevant_evaluation": [unit([], 50.0)],
        "not_informative": [unit(NOT_ASSOCIATED, 50.0)],
        "informative_sex_covered": [unit(ASSOCIATED, 50.0)],
        "informative_other_sex_only": [unit(ASSOCIATED, 100.0)],
        "informative_sex_unverified": [unit(ASSOCIATED, None)],
    }[row["eval"]]
    gi["evaluation"]["units"] = units

    # G11 and G12 ----------------------------------------------------------
    if row["ref"] == "unavailable":
        gi["reference_distribution"] = {"available": False, "detail": "no panel for this group"}
    elif row["ref"] == "sensitive":
        gi["reference_distribution"]["reference_sensitive"] = True
        gi["reference_distribution"]["reference_sensitive_pairs"] = [["CEU", "TSI"]]
    elif row["ref"] == "sensitivity_unreported":
        gi["reference_distribution"]["reference_sensitive"] = "unknown"
    return gi


def observed(result: dict) -> dict:
    """The part of a real decision the model covers, in the table's encoding."""
    primary = result["primary_reason"]
    return {
        "status": result["status"],
        "primary_code": None if primary is None else CODES.index(primary["code"]),
        "primary_rule": None if primary is None else primary["rule"],
        "reason_codes": [CODES.index(c) for c in result["reason_codes"]],
        "allowed": [result["allowed_claims"]["raw_score"],
                    result["allowed_claims"]["standardized_score"],
                    result["allowed_claims"]["percentile"],
                    result["allowed_claims"]["absolute_risk"]],
        "outcomes": [r["outcome"] for r in result["rule_trace"]],
        "effects": [r["effect"] for r in result["rule_trace"]],
        "codes": [[CODES.index(c) for c in r["codes"]] for r in result["rule_trace"]],
        "rules": [r["rule"] for r in result["rule_trace"]],
    }


def wanted(row: dict) -> dict:
    return {
        "status": row["status"],
        "primary_code": row["primary_code"],
        "primary_rule": row["primary_rule"],
        "reason_codes": row["reason_codes"],
        "allowed": row["allowed"],
        "outcomes": [OUTCOME_OF[c] for c in row["outcomes"]],
        "effects": [EFFECT_OF[c] for c in row["effects"]],
        "codes": row["codes"],
        "rules": ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "G11", "G12"],
    }


def test_the_shipped_calibration_is_the_one_the_model_was_generated_from():
    """The thresholds the gate states are the ones `Codes.lean` carries.

    If the calibration moves, the exported constants move with it; this fails
    first if the committed table was generated against an older config.
    """
    assert CONFIG["_canonical"] is True
    assert CONFIG["scoreability"]["r_min"] == 0.90
    assert CONFIG["allele_harmonisation"]["max_mismatch_fraction"] == 0.05
    assert CONFIG["placement"]["min_sites"] == 200
    assert CONFIG["placement"]["min_stability"] == 0.95
    text = (ROOT / "formal" / "lean" / "ClawBio" / "PrsGate" / "Codes.lean").read_text()
    assert f'def calibrationVersion : String := "{CONFIG["calibration_version"]}"' in text
    assert f"def codeCount : Nat := {len(gate.REASON_CODES)}" in text


@pytest.mark.slow
@pytest.mark.parametrize("g2", ["additive", "unsupported", "unreported",
                                "unsupported_and_unreported"])
def test_python_matches_model(g2):
    """`evaluate` agrees with the model on every input of the space.

    One test per G2 state, each covering every other gate's states, so a
    failure lists the inputs it disagrees on rather than only the first.
    """
    mismatches = []
    checked = 0
    for row in ROWS:
        if row["g2"] != g2:
            continue
        checked += 1
        result = gate.evaluate(build(row), CONFIG)
        got, want = observed(result), wanted(row)
        if got != want:
            differing = {k: (want[k], got[k]) for k in want if want[k] != got[k]}
            mismatches.append(f"{[row[f] for f in _TABLE['fields'][:9]]}: {differing}")
    assert mismatches == [], "\n".join(mismatches[:5])
    assert checked == len(ROWS) // 4, checked


def test_the_whole_space_is_replayed():
    """Every input of the model's space is covered by the tests above."""
    assert len(ROWS) == 29_376
    assert sorted({row["g2"] for row in ROWS}) == [
        "additive", "unreported", "unsupported", "unsupported_and_unreported"]
    keys = {tuple(row[f] for f in _TABLE["fields"][:9]) for row in ROWS}
    assert len(keys) == len(ROWS)


def test_every_gate_outcome_of_the_model_occurs_in_the_table():
    """No gate is modelled with an outcome the space never reaches."""
    for position in range(12):
        seen = {row["outcomes"][position] for row in ROWS}
        assert seen, position
        # G1 passes on every input of this space; the invalid path is tested
        # separately below because it short-circuits the other eleven gates.
        assert seen == {"P"} if position == 0 else seen <= {"P", "F", "N"}
    assert {row["status"] for row in ROWS} == {"SUPPORTED", "RAW_ONLY", "ABSTAIN"}


def test_an_unusable_gate_input_abstains_with_a_code():
    """The gate's floor, which `anInvalidGateInputAbstains` proves.

    `evaluate` never raises: a malformed input returns ABSTAIN with
    INVALID_GATE_INPUT and a single G1 row, and nothing may be reported.
    """
    for bad in ({}, {"schema": "nope"}, [], None, {"schema": gate.INPUT_SCHEMA}):
        result = gate.evaluate(bad, CONFIG)
        assert result["status"] == "ABSTAIN", bad
        assert result["primary_reason"]["code"] == "INVALID_GATE_INPUT"
        assert result["primary_reason"]["rule"] == "G1"
        assert [r["rule"] for r in result["rule_trace"]] == ["G1"]
        assert result["allowed_claims"] == {"raw_score": False, "standardized_score": False,
                                            "percentile": False, "absolute_risk": False}


def test_a_gate_input_that_breaks_a_rule_mid_flight_still_fails_closed():
    """`evaluate`'s except clause is the same floor, reached a different way.

    A `weight_loss_by_status` whose values pass validation but whose status
    names are unhashable in `LOSS_CODES` would raise inside G5. The input
    below instead drives a TypeError through the placement comparison by a
    route the validator does not cover, and the result is still ABSTAIN.
    """
    gi = base_input()
    gi["evaluation"]["units"] = [{"code": GROUP, "pooled": False, "n": "many",
                                  "metrics": [{"ci_lower": 1.2, "ci_upper": 1.4, "null": 1.0}]}]
    result = gate.evaluate(gi, CONFIG)
    assert result["status"] == "ABSTAIN"
    assert result["primary_reason"]["code"] == "INVALID_GATE_INPUT"
    assert "malformed input" in result["primary_reason"]["detail"]


def test_no_failed_rule_is_reported_without_a_code():
    """`noFailedRuleHasAnEmptyCodeList`, replayed on the real traces.

    `_finish` indexes `primary["codes"][0]`. Over the whole space — and over
    the invalid-input path — no failed rule reaches it with nothing to index.
    """
    offenders = []
    for row in ROWS:
        for position, outcome in enumerate(row["outcomes"]):
            if outcome == "F" and not row["codes"][position]:
                offenders.append((row, position))
    assert offenders == []
    # Spot-check against the real gate rather than the table alone.
    for row in ROWS[::997]:
        result = gate.evaluate(build(row), CONFIG)
        for rule in result["rule_trace"]:
            if rule["outcome"] == "fail":
                assert rule["codes"], (row, rule["rule"])
                assert rule["codes"][0] in gate.REASON_CODES
