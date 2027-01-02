"""Tests for target-validation-scorer — evidence-grounded target validation."""

import json
import sys
from pathlib import Path

import pytest
from hypothesis import given, strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from target_validation_scorer import (
    InputFieldError,
    main,
    score_disease_association,
    score_druggability,
    score_chemical_matter,
    score_clinical_precedent,
    score_structural_data,
    compute_safety_penalty,
    decide,
    build_rationale,
    validate_target,
    generate_report,
    DEMO_DATA,
)


# ---------------------------------------------------------------------------
# score_disease_association
# ---------------------------------------------------------------------------

class TestScoreDiseaseAssociation:
    def test_none_input(self):
        r = score_disease_association(None)
        assert r["score"] is None
        assert r["confidence"] == "low"

    def test_high_score(self):
        r = score_disease_association({"overall_score": 0.8})
        assert r["score"] == 20
        assert r["confidence"] == "high"

    def test_medium_score(self):
        r = score_disease_association({"overall_score": 0.5})
        assert r["score"] == 10
        assert r["confidence"] == "medium"

    def test_low_score(self):
        r = score_disease_association({"overall_score": 0.2})
        assert r["score"] == 0
        assert r["confidence"] == "low"

    def test_boundary_0_7(self):
        r = score_disease_association({"overall_score": 0.7})
        assert r["score"] == 20

    def test_boundary_0_4(self):
        r = score_disease_association({"overall_score": 0.4})
        assert r["score"] == 10

    def test_non_finite_association_is_missing_evidence_not_a_scored_zero(self):
        """SKILL.md Safety Rules: missing data is not zero evidence. A NaN
        overall_score is a measurement that did not arrive, so the dimension is
        unscored, not scored 0/20 with the claim of weak evidence."""
        r = score_disease_association({"overall_score": float("nan")})
        assert r["score"] is None
        assert r["confidence"] == "low"

    def test_a_numeric_field_given_as_a_string_names_the_field_and_the_value(self):
        with pytest.raises(InputFieldError) as excinfo:
            score_disease_association({"overall_score": "0.72"})
        assert "disease_association.overall_score" in str(excinfo.value)
        assert "0.72" in str(excinfo.value)


# ---------------------------------------------------------------------------
# score_druggability
# ---------------------------------------------------------------------------

class TestScoreDruggability:
    def test_none_input(self):
        r = score_druggability(None)
        assert r["score"] is None

    def test_kinase_class(self):
        r = score_druggability({"target_class": "kinase", "known_ligands": 0})
        assert r["score"] == 10

    def test_unknown_class(self):
        r = score_druggability({"target_class": "transporter", "known_ligands": 0})
        assert r["score"] == 5

    def test_empty_class(self):
        r = score_druggability({"target_class": "", "known_ligands": 0})
        assert r["score"] == 0

    def test_ligand_tiers(self):
        assert score_druggability({"target_class": "", "known_ligands": 5})["score"] == 1
        assert score_druggability({"target_class": "", "known_ligands": 50})["score"] == 3
        assert score_druggability({"target_class": "", "known_ligands": 200})["score"] == 5
        assert score_druggability({"target_class": "", "known_ligands": 600})["score"] == 6

    def test_cap_at_20(self):
        r = score_druggability({"target_class": "kinase", "known_ligands": 1000})
        assert r["score"] == 16  # 10 + 6, under cap

    def test_gpcr_class(self):
        r = score_druggability({"target_class": "GPCR", "known_ligands": 0})
        assert r["score"] == 10


# ---------------------------------------------------------------------------
# score_chemical_matter
# ---------------------------------------------------------------------------

class TestScoreChemicalMatter:
    def test_none_input(self):
        r = score_chemical_matter(None)
        assert r["score"] is None

    def test_high_compounds(self):
        r = score_chemical_matter({"bioactive_compounds": 600, "compounds_sub_100nM": 60})
        assert r["score"] == 15  # 8 + 7

    def test_medium_compounds(self):
        r = score_chemical_matter({"bioactive_compounds": 200, "compounds_sub_100nM": 20})
        assert r["score"] == 11  # 6 + 5

    def test_low_compounds(self):
        r = score_chemical_matter({"bioactive_compounds": 5, "compounds_sub_100nM": 1})
        assert r["score"] == 4  # 1 + 3

    def test_zero_compounds(self):
        r = score_chemical_matter({"bioactive_compounds": 0, "compounds_sub_100nM": 0})
        assert r["score"] == 0


# ---------------------------------------------------------------------------
# score_clinical_precedent
# ---------------------------------------------------------------------------

class TestScoreClinicalPrecedent:
    def test_none_input(self):
        r = score_clinical_precedent(None)
        assert r["score"] is None

    def test_phase_1_plus(self):
        r = score_clinical_precedent({"max_phase": 2})
        assert r["score"] == 20
        assert r["confidence"] == "high"

    def test_trials_but_no_phase(self):
        r = score_clinical_precedent({"max_phase": 0, "trials_active": 3})
        assert r["score"] == 10

    def test_nothing(self):
        r = score_clinical_precedent({"max_phase": 0, "trials_active": 0, "trials_completed": 0})
        assert r["score"] == 0


# ---------------------------------------------------------------------------
# score_structural_data
# ---------------------------------------------------------------------------

class TestScoreStructuralData:
    def test_none_input(self):
        r = score_structural_data(None)
        assert r["score"] is None

    def test_full_structural(self):
        r = score_structural_data({
            "pdb_structures": 5,
            "co_crystal_ligands": True,
            "best_resolution_A": 1.8,
        })
        assert r["score"] == 20
        assert r["confidence"] == "high"

    def test_pdb_only(self):
        r = score_structural_data({
            "pdb_structures": 1,
            "co_crystal_ligands": False,
            "best_resolution_A": 3.5,
        })
        assert r["score"] == 10

    def test_alphafold_only(self):
        r = score_structural_data({
            "pdb_structures": 0,
            "alphafold_available": True,
        })
        assert r["score"] == 10

    def test_nothing(self):
        r = score_structural_data({
            "pdb_structures": 0,
            "alphafold_available": False,
        })
        assert r["score"] == 0

    def test_a_better_resolution_never_lowers_the_structural_score(self):
        """`good_res = (resolution or 99) < 2.5` read a resolution of 0.0 A as
        absent, so a co-crystal structure reported at 0.0 A scored 10 while the
        same structure at 1.0 A scored 20: more evidence, a lower score."""
        ev = {"pdb_structures": 15, "co_crystal_ligands": True}
        at_zero = score_structural_data({**ev, "best_resolution_A": 0.0})["score"]
        at_one = score_structural_data({**ev, "best_resolution_A": 1.0})["score"]
        assert at_zero == at_one == 20

    def test_an_absent_resolution_is_still_not_a_good_resolution(self):
        """The default of 99 A stands: no reported resolution is not < 2.5 A."""
        r = score_structural_data({"pdb_structures": 15, "co_crystal_ligands": True})
        assert r["score"] == 10


# ---------------------------------------------------------------------------
# compute_safety_penalty
# ---------------------------------------------------------------------------

class TestComputeSafetyPenalty:
    def test_empty_signals(self):
        total, flags = compute_safety_penalty([])
        assert total == 0
        assert flags == []

    def test_none_signals(self):
        total, flags = compute_safety_penalty(None)
        assert total == 0

    def test_single_penalty(self):
        total, flags = compute_safety_penalty([
            {"risk": "hepatotoxicity", "penalty": -10, "tier": "T2", "evidence": "rat study"}
        ])
        assert total == -10
        assert len(flags) == 1
        assert flags[0]["risk"] == "hepatotoxicity"

    def test_multiple_penalties_accumulate(self):
        total, _ = compute_safety_penalty([
            {"risk": "a", "penalty": -5},
            {"risk": "b", "penalty": -8},
        ])
        assert total == -13

    def test_a_positive_penalty_is_refused_rather_than_added_to_the_score(self):
        """SKILL.md: "Safety penalties reduce the final score". A positive value
        in `penalty` is not a penalty, and adding it raised a 91-point target to
        116 -- above the 100-point scale and into GO. It is named as an input
        error, like any other malformed numeric field."""
        with pytest.raises(InputFieldError) as exc:
            compute_safety_penalty([{"risk": "a", "penalty": 25}])
        assert "evidence.safety_signals.penalty" in str(exc.value)
        assert "25" in str(exc.value)

    def test_a_penalty_of_zero_is_still_accepted(self):
        """The demo carries a 0-penalty signal: a flagged risk with no deduction
        is evidence to surface, not an input error."""
        total, flags = compute_safety_penalty([{"risk": "a", "penalty": 0}])
        assert total == 0
        assert len(flags) == 1


# ---------------------------------------------------------------------------
# decide
# ---------------------------------------------------------------------------

class TestDecide:
    def test_go(self):
        decision, _ = decide(80)
        assert decision == "GO"

    def test_conditional_go(self):
        decision, _ = decide(60)
        assert decision == "CONDITIONAL_GO"

    def test_review(self):
        decision, _ = decide(30)
        assert decision == "REVIEW"

    def test_no_go(self):
        decision, _ = decide(10)
        assert decision == "NO_GO"

    def test_boundary_75(self):
        decision, _ = decide(75)
        assert decision == "GO"

    def test_boundary_50(self):
        decision, _ = decide(50)
        assert decision == "CONDITIONAL_GO"

    def test_boundary_25(self):
        decision, _ = decide(25)
        assert decision == "REVIEW"

    def test_zero(self):
        decision, _ = decide(0)
        assert decision == "NO_GO"


# ---------------------------------------------------------------------------
# build_rationale
# ---------------------------------------------------------------------------

class TestBuildRationale:
    def test_includes_decision(self):
        sub = {"dim1": {"score": 18}, "dim2": {"score": 5}, "dim3": {"score": None}}
        text = build_rationale("TGFBR1", "IPF", sub, [], "GO")
        assert "GO" in text

    def test_includes_strong_and_weak(self):
        sub = {"strong_dim": {"score": 16}, "weak_dim": {"score": 3}}
        text = build_rationale("T", "D", sub, [], "REVIEW")
        assert "Strong evidence" in text
        assert "Weak evidence" in text

    def test_includes_safety_concerns(self):
        flags = [{"risk": "cardiotoxicity", "penalty": -15}]
        text = build_rationale("T", "D", {"d": {"score": 10}}, flags, "NO_GO")
        assert "cardiotoxicity" in text


# ---------------------------------------------------------------------------
# validate_target (integration)
# ---------------------------------------------------------------------------

class TestValidateTarget:
    def test_with_demo_data(self):
        data = json.loads(DEMO_DATA.read_text())
        result = validate_target(data)
        assert result["target"] == data["target"]
        assert "decision" in result
        assert result["decision"] in ("GO", "CONDITIONAL_GO", "REVIEW", "NO_GO")
        assert result["adjusted_score"] >= 0
        assert result["raw_score"] == sum(
            v["score"] for v in result["sub_scores"].values() if v["score"] is not None
        )

    def test_no_evidence_at_all_publishes_no_decision(self):
        """Zero coverage cannot support a verdict: a target nobody looked at is
        not a target that failed. No threshold is needed to know that."""
        result = validate_target({"target": "X", "evidence": {}})
        assert result["raw_score"] == 0
        assert result["decision"] == "INSUFFICIENT_EVIDENCE"
        assert result["coverage"]["dimensions_scored"] == 0

    def test_unmeasured_dimensions_withhold_the_tier_and_are_named(self):
        """Four unqueried dimensions must not act as zeros against a denominator
        of 100. SKILL.md Safety Rules: missing data is not zero evidence."""
        result = validate_target({"target": "TGFBR1", "evidence": {
            "disease_association": {"overall_score": 0.72},
        }})
        assert result["raw_score"] == 20
        assert result["decision"] == "INSUFFICIENT_EVIDENCE"
        assert result["coverage"] == {
            "dimensions_scored": 1,
            "dimensions_total": 5,
            "score_denominator": 20,
            "unscored_dimensions": ["druggability", "chemical_matter",
                                    "clinical_precedent", "structural_data"],
        }

    def test_coverage_is_complete_when_every_dimension_was_measured(self):
        result = validate_target(json.loads(DEMO_DATA.read_text()))
        assert result["coverage"]["dimensions_scored"] == 5
        assert result["coverage"]["score_denominator"] == 100
        assert result["decision"] in ("GO", "CONDITIONAL_GO", "REVIEW", "NO_GO")


# ---------------------------------------------------------------------------
# generate_report
# ---------------------------------------------------------------------------

class TestGenerateReport:
    def test_report_structure(self, tmp_path):
        data = json.loads(DEMO_DATA.read_text())
        result = validate_target(data)
        report_path = generate_report(result, tmp_path)
        text = report_path.read_text()
        assert "# Target Validation Report" in text
        assert "Scoring summary" in text
        assert "Sub-scores" in text
        assert "Rationale" in text
        assert "research and educational tool" in text

    def test_report_states_the_denominator_the_score_rests_on(self, tmp_path):
        result = validate_target({"target": "TGFBR1", "evidence": {
            "disease_association": {"overall_score": 0.72},
        }})
        text = generate_report(result, tmp_path).read_text()
        assert "| Raw score | 20 / 20 |" in text
        assert "| Dimensions scored | 1 of 5 |" in text
        assert "INSUFFICIENT_EVIDENCE" in text

    def test_creates_output_dir(self, tmp_path):
        result = validate_target({"target": "T", "evidence": {}})
        out = tmp_path / "new_dir"
        path = generate_report(result, out)
        assert path.exists()


# ---------------------------------------------------------------------------
# Coverage properties
# ---------------------------------------------------------------------------

DIMENSION_NAMES = (
    "disease_association", "druggability", "chemical_matter",
    "clinical_precedent", "structural_data",
)


@given(scored=st.sets(st.sampled_from(DIMENSION_NAMES)))
def test_a_tier_is_published_only_when_every_dimension_was_scored(scored):
    """Coverage is scored-of-total, the denominator follows it, and the tier
    appears only at full coverage — no partial coverage threshold exists."""
    from target_validation_scorer import coverage_of, decide_with_coverage

    sub_scores = {
        dim: {"score": 20 if dim in scored else None} for dim in DIMENSION_NAMES
    }
    coverage = coverage_of(sub_scores)
    assert coverage["dimensions_scored"] == len(scored)
    assert coverage["dimensions_total"] == len(DIMENSION_NAMES)
    assert coverage["score_denominator"] == 20 * len(scored)
    assert set(coverage["unscored_dimensions"]) == set(DIMENSION_NAMES) - scored
    decision, _ = decide_with_coverage(20 * len(scored), coverage)
    assert (decision == "INSUFFICIENT_EVIDENCE") == (len(scored) < len(DIMENSION_NAMES))


# ---------------------------------------------------------------------------
# CLI input errors
# ---------------------------------------------------------------------------

class TestCliInputErrors:
    def test_a_string_in_a_numeric_field_exits_with_a_named_error(self, tmp_path, capsys):
        bad = tmp_path / "bad.json"
        bad.write_text(json.dumps({
            "target": "TGFBR1",
            "evidence": {"disease_association": {"overall_score": "0.72"}},
        }))
        with pytest.raises(SystemExit) as excinfo:
            main(["--input", str(bad), "--output", str(tmp_path / "out")])
        assert excinfo.value.code != 0
        err = capsys.readouterr().err
        assert "disease_association.overall_score" in err
        assert "Traceback" not in err
