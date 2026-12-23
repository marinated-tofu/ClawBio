"""Known-answer and property tests for target-validation-scorer.

The expected values here come from outside the implementation:

* The scoring contract published in `skills/target-validation-scorer/SKILL.md`
  ("Scoring components (0-100 total)", "Component-level scoring rules",
  "Safety penalties", "Decision tiers", "Safety Rules"). AGENTS.md
  ("Known-answer tests for scores and classifications") names a function's own
  documented contract as a valid outside source.
* Hand arithmetic over that contract, written out in each docstring.
* Public facts about the demo target that do not come from this repo: TGFBR1
  (ALK5) is a serine/threonine protein kinase receptor, i.e. a member of the
  kinase target class the rubric calls tractable.
* The Open Targets association score is a unit-interval value (0-1), so a
  figure such as 72 is a percentage pasted into a fraction field, not a score.

Nothing below is copied from the skill's current output.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from hypothesis import HealthCheck, assume, example, given, settings
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from target_validation_scorer import (  # noqa: E402
    DEMO_DATA,
    compute_safety_penalty,
    decide,
    generate_report,
    main,
    score_chemical_matter,
    score_clinical_precedent,
    score_disease_association,
    score_druggability,
    score_structural_data,
    validate_target,
)

DIMENSIONS = (
    "disease_association",
    "druggability",
    "chemical_matter",
    "clinical_precedent",
    "structural_data",
)

# A target where every dimension sits in the rubric's top band.
PERFECT_EVIDENCE = {
    "disease_association": {"overall_score": 0.9},
    "druggability": {"target_class": "kinase", "known_ligands": 900},
    "chemical_matter": {"bioactive_compounds": 900, "compounds_sub_100nM": 120},
    "clinical_precedent": {"max_phase": 3},
    "structural_data": {
        "pdb_structures": 9,
        "co_crystal_ligands": True,
        "best_resolution_A": 1.9,
    },
}


def perfect(**overrides):
    evidence = {key: dict(value) for key, value in PERFECT_EVIDENCE.items()}
    evidence.update(overrides)
    return {"target": "TESTGENE", "disease": "test disease", "evidence": evidence}


# ---------------------------------------------------------------------------
# The documented maximum must be reachable
# ---------------------------------------------------------------------------


class TestDocumentedMaximumIsReachable:
    """SKILL.md "Scoring components (0-100 total)" gives every dimension a max
    score of 20 and the total a max of 100, and the decision tiers (GO at >= 75)
    are stated against that 100-point scale. A target in the top band of all
    five dimensions must therefore score 100."""

    def test_top_band_scores_20_per_dimension(self):
        result = validate_target(perfect())
        for dimension in DIMENSIONS:
            assert result["sub_scores"][dimension]["score"] == 20, dimension

    def test_top_band_scores_100_overall(self):
        assert validate_target(perfect())["raw_score"] == 100

    def test_druggability_top_band_is_20(self):
        """SKILL.md: "20: Target class has established tractability (kinase,
        GPCR, protease) and known ligands in ChEMBL"."""
        got = score_druggability({"target_class": "kinase", "known_ligands": 900})
        assert got["score"] == 20

    def test_chemical_matter_top_band_is_20(self):
        """SKILL.md: "20: Multiple bioactive compounds in ChEMBL with
        sub-micromolar activity"."""
        got = score_chemical_matter({"bioactive_compounds": 900, "compounds_sub_100nM": 120})
        assert got["score"] == 20

    def test_no_dimension_exceeds_20(self):
        scorers = (
            (score_disease_association, {"overall_score": 1.0}),
            (score_druggability, {"target_class": "kinase", "known_ligands": 10**6}),
            (score_chemical_matter, {"bioactive_compounds": 10**6, "compounds_sub_100nM": 10**6}),
            (score_clinical_precedent, {"max_phase": 4, "trials_active": 99}),
            (
                score_structural_data,
                {"pdb_structures": 99, "co_crystal_ligands": True, "best_resolution_A": 1.0},
            ),
        )
        for scorer, evidence in scorers:
            assert scorer(evidence)["score"] <= 20, scorer.__name__


# ---------------------------------------------------------------------------
# Safety penalties
# ---------------------------------------------------------------------------


class TestSafetyPenaltiesOnlySubtract:
    """SKILL.md "Safety penalties (applied after scoring)" lists every penalty as
    a negative adjustment (-10, -5 to -20). A safety signal can never raise a
    target's score, however the caller signed the magnitude."""

    def test_magnitude_given_unsigned_still_subtracts(self):
        total, flags = compute_safety_penalty([{"risk": "hepatotoxicity", "penalty": 10}])
        assert total == -10
        assert flags[0]["penalty"] == -10

    def test_unsigned_magnitude_does_not_raise_the_adjusted_score(self):
        """Hand arithmetic: raw 100, one -10 penalty, so 90."""
        data = perfect()
        data["evidence"]["safety_signals"] = [{"risk": "essential gene", "penalty": 10}]
        result = validate_target(data)
        assert result["raw_score"] == 100
        assert result["safety_penalty"] == -10
        assert result["adjusted_score"] == 90

    def test_zero_penalty_signal_is_still_reported_as_a_concern(self):
        """SKILL.md Safety Rules: "Evidence conflicts must be surfaced ... both
        must be reported — not averaged away." A monitored risk scored at 0 is
        still a risk the reader must see."""
        data = perfect()
        data["evidence"]["safety_signals"] = [
            {"risk": "tumour promotion concern", "penalty": 0, "severity": "medium"}
        ]
        result = validate_target(data)
        assert "tumour promotion concern" in result["rationale"]

    def test_adjusted_score_never_negative(self):
        data = perfect(disease_association=None, druggability=None, chemical_matter=None)
        data["evidence"]["safety_signals"] = [{"risk": "r", "penalty": -500}]
        assert validate_target(data)["adjusted_score"] == 0


class TestSystemicLiabilityPrefersConditionalGo:
    """SKILL.md: "If a target has strong disease relevance but also major
    systemic safety liability, prefer CONDITIONAL_GO over GO."""

    def test_high_severity_signal_caps_at_conditional_go(self):
        data = perfect()
        data["evidence"]["safety_signals"] = [
            {
                "risk": "TGF-beta systemic pathway involvement",
                "severity": "high",
                "penalty": -5,
                "mitigation": "selective ALK5 inhibition",
            }
        ]
        result = validate_target(data)
        assert result["adjusted_score"] == 95
        assert result["decision"] == "CONDITIONAL_GO"

    def test_large_penalty_counts_as_major_liability(self):
        data = perfect()
        data["evidence"]["safety_signals"] = [{"risk": "cardiac valve lesions", "penalty": -15}]
        result = validate_target(data)
        assert result["adjusted_score"] == 85
        assert result["decision"] == "CONDITIONAL_GO"

    def test_minor_safety_signal_does_not_block_go(self):
        data = perfect()
        data["evidence"]["safety_signals"] = [
            {"risk": "mild rash in rodents", "severity": "low", "penalty": -5}
        ]
        assert validate_target(data)["decision"] == "GO"


# ---------------------------------------------------------------------------
# Missing data is not zero evidence
# ---------------------------------------------------------------------------


class TestMissingDataIsNotZeroEvidence:
    """SKILL.md Safety Rules: "Missing data is not zero evidence. If a query
    returns nothing, the sub-score is null with confidence: low, not scored as
    0." A dimension nobody queried must not be reported as a failed dimension,
    and must not produce the verdict "Target lacks fundamental validation"."""

    def test_unqueried_dimensions_are_not_scored_as_zero(self):
        data = perfect(chemical_matter=None, structural_data=None)
        result = validate_target(data)
        assert result["sub_scores"]["chemical_matter"]["score"] is None
        assert result["dimensions_scored"] == 3
        assert result["assessable_max"] == 60
        assert result["raw_score"] == 60

    def test_partial_coverage_never_reports_no_go(self):
        """Only disease association queried, and it is weak: 0 of an assessable
        20. On the 100-point scale that is NO_GO ("Target lacks fundamental
        validation"), which asserts four dimensions nobody looked at."""
        data = {
            "target": "TESTGENE",
            "evidence": {"disease_association": {"overall_score": 0.1}},
        }
        result = validate_target(data)
        assert result["raw_score"] == 0
        assert result["decision"] == "REVIEW"
        assert result["coverage_complete"] is False

    def test_partial_coverage_does_not_award_go(self):
        """Four dimensions at 20 is 80 raw, which clears the 75 GO threshold —
        but the fifth was never queried, so the evidence is not "strong across
        multiple dimensions" in the complete sense the GO tier describes."""
        data = perfect(structural_data=None)
        result = validate_target(data)
        assert result["raw_score"] == 80
        assert result["decision"] == "CONDITIONAL_GO"

    def test_complete_coverage_can_reach_go(self):
        result = validate_target(perfect())
        assert result["coverage_complete"] is True
        assert result["decision"] == "GO"

    def test_report_states_the_assessable_maximum(self, tmp_path):
        """A report that prints "60 / 100" when only three dimensions were
        queried understates the target by 40 points of silence."""
        data = perfect(chemical_matter=None, structural_data=None)
        text = generate_report(validate_target(data), tmp_path).read_text()
        assert "60 / 60" in text
        assert "3 of 5" in text


# ---------------------------------------------------------------------------
# Input validation (SKILL.md Workflow step 2)
# ---------------------------------------------------------------------------


class TestInputValidation:
    """SKILL.md Workflow step 2: "Validate input (skill): Check that the JSON
    contains a `target` field and an `evidence` block with at least one
    dimension populated."""

    def test_missing_target_is_rejected(self):
        with pytest.raises(ValueError, match="target"):
            validate_target({"evidence": PERFECT_EVIDENCE})

    def test_blank_target_is_rejected(self):
        with pytest.raises(ValueError, match="target"):
            validate_target({"target": "   ", "evidence": PERFECT_EVIDENCE})

    def test_empty_evidence_is_rejected(self):
        with pytest.raises(ValueError, match="evidence"):
            validate_target({"target": "TESTGENE", "evidence": {}})

    def test_safety_signals_alone_are_not_evidence(self):
        with pytest.raises(ValueError, match="evidence"):
            validate_target(
                {"target": "T", "evidence": {"safety_signals": [{"risk": "r", "penalty": -5}]}}
            )

    def test_cli_reports_a_bad_input_without_a_traceback(self, tmp_path, capsys):
        bad = tmp_path / "bad.json"
        bad.write_text("{not json")
        with pytest.raises(SystemExit) as exc:
            main(["--input", str(bad), "--output", str(tmp_path / "out")])
        assert exc.value.code == 2
        assert "JSON" in capsys.readouterr().err

    def test_cli_reports_missing_evidence_without_a_traceback(self, tmp_path, capsys):
        bad = tmp_path / "empty.json"
        bad.write_text(json.dumps({"target": "TESTGENE", "evidence": {}}))
        with pytest.raises(SystemExit) as exc:
            main(["--input", str(bad), "--output", str(tmp_path / "out")])
        assert exc.value.code == 2
        assert "evidence" in capsys.readouterr().err

    def test_cli_reports_a_missing_file_without_a_traceback(self, tmp_path, capsys):
        with pytest.raises(SystemExit) as exc:
            main(["--input", str(tmp_path / "nope.json"), "--output", str(tmp_path / "out")])
        assert exc.value.code == 2
        assert "nope.json" in capsys.readouterr().err


class TestAssociationScoreUnits:
    """Open Targets publishes its overall association score on the unit
    interval (0-1); the rubric's ">= 0.7" band is written against that scale.
    A value such as 72 is a percentage in a fraction field, and scoring it 20
    out of 20 turns a paste error into top-band disease evidence."""

    def test_percentage_in_a_fraction_field_is_rejected(self):
        with pytest.raises(ValueError, match="0 and 1"):
            score_disease_association({"overall_score": 72})

    def test_negative_association_is_rejected(self):
        with pytest.raises(ValueError, match="0 and 1"):
            score_disease_association({"overall_score": -0.5})

    def test_one_is_accepted(self):
        assert score_disease_association({"overall_score": 1})["score"] == 20


class TestMalformedNumbersDoNotCrash:
    """Evidence is assembled by an agent from several APIs, so a field can
    arrive as null or as a string. A null max_phase means "not looked up",
    which the rubric scores as no translational precedent, not as a crash."""

    def test_null_max_phase(self):
        assert score_clinical_precedent({"max_phase": None})["score"] == 0

    def test_string_max_phase(self):
        assert score_clinical_precedent({"max_phase": "2"})["score"] == 20

    def test_unparseable_max_phase_is_not_precedent(self):
        assert score_clinical_precedent({"max_phase": "unknown"})["score"] == 0

    def test_null_counts_in_other_dimensions(self):
        assert score_druggability({"target_class": "kinase", "known_ligands": None})["score"] == 10
        assert score_chemical_matter({"bioactive_compounds": None})["score"] == 0
        assert score_structural_data({"pdb_structures": None, "alphafold_available": True})["score"] == 10


# ---------------------------------------------------------------------------
# Decision tiers, straight from the SKILL.md table
# ---------------------------------------------------------------------------


class TestDecisionTierTable:
    """SKILL.md "Decision tiers": 75-100 GO, 50-74 CONDITIONAL_GO,
    25-49 REVIEW, 0-24 NO_GO."""

    @pytest.mark.parametrize(
        "score,expected",
        [
            (100, "GO"),
            (75, "GO"),
            (74, "CONDITIONAL_GO"),
            (50, "CONDITIONAL_GO"),
            (49, "REVIEW"),
            (25, "REVIEW"),
            (24, "NO_GO"),
            (0, "NO_GO"),
        ],
    )
    def test_tier_boundaries(self, score, expected):
        assert decide(score)[0] == expected


# ---------------------------------------------------------------------------
# Demo data
# ---------------------------------------------------------------------------


class TestDemoData:
    """The shipped demo is TGFBR1 (ALK5) in idiopathic pulmonary fibrosis.
    TGFBR1 is a serine/threonine kinase receptor, so it sits in the rubric's
    tractable kinase class; the demo also carries a high-severity systemic
    TGF-beta liability, which SKILL.md says must land on CONDITIONAL_GO rather
    than GO."""

    def test_demo_is_a_kinase_in_the_tractable_class(self):
        data = json.loads(DEMO_DATA.read_text())
        assert data["evidence"]["druggability"]["target_class"] == "kinase"
        assert score_druggability(data["evidence"]["druggability"])["score"] == 20

    def test_demo_scores_every_dimension_in_the_top_band(self):
        """Hand arithmetic over the demo's own evidence: association 0.72 >= 0.7
        (20); kinase class (10) + 847 ligands (10) = 20; 847 compounds (10) + 89
        sub-100nM (10) = 20; max_phase 3 >= 1 (20); 15 PDB structures with a
        co-crystal ligand at 1.8 A < 2.5 A (20). Total 100."""
        result = validate_target(json.loads(DEMO_DATA.read_text()))
        assert result["raw_score"] == 100
        assert result["coverage_complete"] is True

    def test_demo_lands_on_conditional_go(self):
        """100 raw, -17 from the high-severity systemic TGF-beta signal plus 0
        from the monitored tumour-promotion signal, so 83 — which the tier table
        calls GO, but the systemic-liability rule holds at CONDITIONAL_GO."""
        result = validate_target(json.loads(DEMO_DATA.read_text()))
        assert result["safety_penalty"] == -17
        assert result["adjusted_score"] == 83
        assert result["decision"] == "CONDITIONAL_GO"

    def test_demo_surfaces_both_safety_signals(self):
        result = validate_target(json.loads(DEMO_DATA.read_text()))
        assert len(result["safety_flags"]) == 2
        assert "Tumor promotion concern" in result["rationale"]

    def test_demo_writes_every_promised_output(self, tmp_path):
        out = tmp_path / "out"
        main(["--demo", "--output", str(out)])
        for name in (
            "report.md",
            "validation_report.json",
            "figures/scoring_summary.png",
            "reproducibility/commands.sh",
            "reproducibility/environment.yml",
            "reproducibility/checksums.sha256",
        ):
            assert (out / name).is_file(), name

    def test_report_carries_the_clawbio_disclaimer(self, tmp_path):
        out = tmp_path / "out"
        main(["--demo", "--output", str(out)])
        text = (out / "report.md").read_text()
        assert "not a medical device" in text

    def test_report_holds_no_absolute_input_path(self, tmp_path):
        """AGENTS.md Code Style: reports must not carry the absolute path of an
        input, because reports are shared."""
        out = tmp_path / "out"
        main(["--demo", "--output", str(out)])
        assert str(DEMO_DATA) not in (out / "report.md").read_text()
        assert str(DEMO_DATA) not in (out / "validation_report.json").read_text()


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------

score_band = st.integers(min_value=0, max_value=20)


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    association=st.floats(0, 1, allow_nan=False),
    ligands=st.integers(0, 5000),
    compounds=st.integers(0, 5000),
    potent=st.integers(0, 5000),
    phase=st.integers(0, 4),
    pdbs=st.integers(0, 50),
)
def test_every_sub_score_stays_in_its_documented_range(
    association, ligands, compounds, potent, phase, pdbs
):
    """SKILL.md caps each dimension at 20 and the total at 100."""
    data = {
        "target": "T",
        "evidence": {
            "disease_association": {"overall_score": association},
            "druggability": {"target_class": "kinase", "known_ligands": ligands},
            "chemical_matter": {"bioactive_compounds": compounds, "compounds_sub_100nM": potent},
            "clinical_precedent": {"max_phase": phase},
            "structural_data": {"pdb_structures": pdbs, "co_crystal_ligands": True,
                                "best_resolution_A": 2.0},
        },
    }
    result = validate_target(data)
    for dimension in DIMENSIONS:
        assert 0 <= result["sub_scores"][dimension]["score"] <= 20, dimension
    assert 0 <= result["raw_score"] <= 100
    assert 0 <= result["adjusted_score"] <= 100


@settings(max_examples=200, deadline=None)
@given(
    ligands=st.integers(0, 5000),
    extra=st.integers(1, 5000),
    compounds=st.integers(0, 5000),
    potent=st.integers(0, 5000),
)
def test_more_evidence_never_lowers_a_sub_score(ligands, extra, compounds, potent):
    """AGENTS.md: "More evidence in one direction never moves the result the
    other way." Finding further ligands or further potent compounds cannot make
    a target look less tractable."""
    base = score_druggability({"target_class": "kinase", "known_ligands": ligands})["score"]
    more = score_druggability({"target_class": "kinase", "known_ligands": ligands + extra})["score"]
    assert more >= base

    base_cm = score_chemical_matter(
        {"bioactive_compounds": compounds, "compounds_sub_100nM": potent}
    )["score"]
    more_cm = score_chemical_matter(
        {"bioactive_compounds": compounds + extra, "compounds_sub_100nM": potent}
    )["score"]
    assert more_cm >= base_cm


@settings(max_examples=200, deadline=None)
@given(penalties=st.lists(st.integers(-40, 40), min_size=1, max_size=5))
@example(penalties=[10])
@example(penalties=[0])
def test_safety_signals_never_raise_the_adjusted_score(penalties):
    """However a caller signs a penalty, safety can only cost points."""
    data = perfect()
    data["evidence"]["safety_signals"] = [
        {"risk": f"risk {i}", "penalty": value} for i, value in enumerate(penalties)
    ]
    result = validate_target(data)
    assert result["safety_penalty"] <= 0
    assert result["adjusted_score"] <= result["raw_score"]


@settings(max_examples=100, deadline=None)
@given(present=st.lists(st.sampled_from(DIMENSIONS), min_size=1, max_size=5, unique=True))
def test_coverage_accounting_is_consistent(present):
    """raw_score is always out of assessable_max, never out of 100 when a
    dimension was not queried."""
    evidence = {name: dict(PERFECT_EVIDENCE[name]) for name in present}
    result = validate_target({"target": "T", "evidence": evidence})
    assert result["dimensions_scored"] == len(present)
    assert result["assessable_max"] == 20 * len(present)
    assert result["raw_score"] <= result["assessable_max"]
    assert result["coverage_complete"] == (len(present) == 5)


@settings(max_examples=100, deadline=None)
@given(present=st.lists(st.sampled_from(DIMENSIONS), min_size=1, max_size=4, unique=True))
def test_incomplete_coverage_is_never_a_final_verdict(present):
    """Neither GO nor NO_GO may be reported while a dimension is unqueried:
    both read as a finished judgement on evidence nobody gathered."""
    evidence = {name: dict(PERFECT_EVIDENCE[name]) for name in present}
    assume(len(evidence) < 5)
    decision = validate_target({"target": "T", "evidence": evidence})["decision"]
    assert decision in ("CONDITIONAL_GO", "REVIEW")
