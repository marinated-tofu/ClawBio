"""Check target-validation-scorer against the Lean model of its scoring.

formal/lean/ClawBio/TargetValidation/ holds a Lean mirror of the five dimension
scorers, the safety penalty, the coverage denominator and the four-band tier.
Rules.lean proves the rules the mirror keeps, and
formal/target-validation-scorer/expected.generated.json carries every input of
the three modelled spaces with the decision expected for it.

The file is written by formal/scripts/export_target_validation_scorer.py, which
finds every threshold and point value by running the shipped scorers over a grid,
and is checked against the Lean model by `lake env lean --run
../scripts/target_validation_scorer_table.lean --check`. This test replays every
row against the real `score_*` functions and the real `validate_target`,
comparing every field of every sub-score and of the decision. It needs no Lean,
so CI runs it on every PR. See formal/README.md.

Numbers in the table are whole numbers of a fixed unit — an association score in
thousandths, a clinical phase in tenths, a resolution in hundredths of an
angstrom — and are handed to the Python as the exact decimal each stands for, so
the replay introduces no rounding the model does not have. `null` in a numeric
field is a **non-finite** measurement and is replayed as `float("nan")`; `null`
for a whole dimension is an absent evidence object.
"""

from __future__ import annotations

import importlib.util
import json
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = (
    ROOT / "skills" / "target-validation-scorer" / "target_validation_scorer.py"
)
EXPECTED = ROOT / "formal" / "target-validation-scorer" / "expected.generated.json"

CLASS_TEXT = {"absent": "", "other": "unclassified family", "tractable": "kinase"}

NAN = float("nan")


def load_module():
    spec = importlib.util.spec_from_file_location("target_validation_scorer", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()
ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
DIMENSION_ROWS = [r for r in ROWS if r["space"] == "dimension"]
TARGET_ROWS = [r for r in ROWS if r["space"] == "target"]

SCORERS = {
    "disease_association": lambda m: m.score_disease_association,
    "druggability": lambda m: m.score_druggability,
    "chemical_matter": lambda m: m.score_chemical_matter,
    "clinical_precedent": lambda m: m.score_clinical_precedent,
    "structural_data": lambda m: m.score_structural_data,
}


def scaled(value: int | None, scale: int) -> float | None:
    """The exact decimal a fixed-unit integer stands for, or NaN for `null`.

    720 thousandths becomes 0.72, whose `float` is the same double as the
    module's own `0.7` comparison would see for a boundary row, so a boundary row
    tests the boundary rather than a floating-point neighbour of it.
    """
    if value is None:
        return NAN
    return float(Decimal(value) / Decimal(scale))


def evidence_dict(dimension: str, ev: dict | None) -> dict | None:
    """One dimension's evidence in the shape the shipped scorer reads."""
    if ev is None:
        return None
    if dimension == "disease_association":
        return {"overall_score": scaled(ev["overall_score_thousandths"], 1000)}
    if dimension == "druggability":
        return {"target_class": CLASS_TEXT[ev["target_class"]],
                "known_ligands": scaled(ev["known_ligands"], 1)}
    if dimension == "chemical_matter":
        return {"bioactive_compounds": scaled(ev["bioactive_compounds"], 1),
                "compounds_sub_100nM": scaled(ev["compounds_sub_100nM"], 1)}
    if dimension == "clinical_precedent":
        return {"max_phase": scaled(ev["max_phase_tenths"], 10),
                "trials_completed": scaled(ev["trials_completed"], 1),
                "trials_active": scaled(ev["trials_active"], 1)}
    return {"pdb_structures": scaled(ev["pdb_structures"], 1),
            "best_resolution_A": scaled(ev["best_resolution_centi_angstrom"], 100),
            "co_crystal_ligands": ev["co_crystal_ligands"],
            "alphafold_available": ev["alphafold_available"]}


def target_input(row: dict) -> dict:
    ev = {dim: evidence_dict(dim, row["evidence"][dim]) for dim in row["evidence"]}
    ev = {dim: obj for dim, obj in ev.items() if obj is not None}
    ev["safety_signals"] = [
        {"risk": f"risk {i}", "penalty": p} for i, p in enumerate(row["safety_penalties"])
    ]
    return {"target": "T", "disease": "D", "evidence": ev}


def row_key(row: dict) -> str:
    if row["space"] == "dimension":
        return f"{row['dimension']} {json.dumps(row['evidence'], sort_keys=True)}"
    return (f"{json.dumps(row['evidence'], sort_keys=True)} "
            f"penalties={row['safety_penalties']}")


def test_the_table_is_the_whole_modelled_space():
    """Sizes match `inputCount`, and no dimension row is duplicated."""
    assert len(DIMENSION_ROWS) == 251
    assert len(TARGET_ROWS) == 3125 + 21
    keys = {row_key(r) for r in DIMENSION_ROWS}
    assert len(keys) == len(DIMENSION_ROWS)


def test_the_exported_constants_are_the_shipped_ones():
    """`Constants.lean` is generated from the shipped module's own values."""
    assert MODULE.DIMENSION_MAX == 20
    assert len(MODULE.DIMENSIONS) == 5
    assert MODULE.NO_DECISION == "INSUFFICIENT_EVIDENCE"
    assert [t[0] for t in MODULE.DECISION_TIERS] == [75, 50, 25, 0]




def test_python_matches_model_on_every_dimension_input():
    """The real scorers answer all 251 dimension inputs as the model does.

    Every field of the sub-score the model carries: the score, the confidence
    label and the `unmeasured` note that names the field whose value did not
    arrive. One test over the whole space, so a failure names every row it
    disagrees on rather than only the first.
    """
    mismatches = []
    for row in DIMENSION_ROWS:
        scorer = SCORERS[row["dimension"]](MODULE)
        got = scorer(evidence_dict(row["dimension"], row["evidence"]))
        want_unmeasured = (
            None if row["unmeasured"] is None
            else f"{row['dimension']}.{row['unmeasured']} is not a finite number"
        )
        if got["score"] != row["score"]:
            mismatches.append(f"{row_key(row)}: score model {row['score']} != code {got['score']}")
        if got["confidence"] != row["confidence"]:
            mismatches.append(
                f"{row_key(row)}: confidence model {row['confidence']} != code {got['confidence']}"
            )
        if got.get("unmeasured") != want_unmeasured:
            mismatches.append(
                f"{row_key(row)}: unmeasured model {want_unmeasured!r} "
                f"!= code {got.get('unmeasured')!r}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_an_unmeasured_dimension_is_never_scored_zero():
    """`anAbsentDimensionIsNeverScored` and `aNonFiniteFieldIsNeverScoredZero`.

    99 of the 251 dimension inputs carry no score: 94 because a deciding field
    was not finite, and 5 because the dimension had no evidence object at all.
    None of them is scored 0.
    """
    unscored = [r for r in DIMENSION_ROWS if r["score"] is None]
    absent = [r for r in unscored if r["evidence"] is None]
    non_finite = [r for r in unscored if r["unmeasured"] is not None]
    assert (len(unscored), len(absent), len(non_finite)) == (99, 5, 94)
    for row in unscored:
        got = SCORERS[row["dimension"]](MODULE)(
            evidence_dict(row["dimension"], row["evidence"])
        )
        assert got["score"] is None, row_key(row)
        assert got["confidence"] == "low", row_key(row)


def test_a_better_resolution_never_lowers_the_structural_score():
    """`aBetterResolutionNeverLowersTheStructuralScore`, in the real code.

    This is the defect `good_res = (resolution or 99) < 2.5` caused: a reported
    0.0 A was read as an absent resolution, so a co-crystal structure at 0.0 A
    scored 10 while the same structure at 0.01 A scored 20.
    """
    rows = [r for r in DIMENSION_ROWS
            if r["dimension"] == "structural_data"
            and r["evidence"] is not None
            and r["evidence"]["pdb_structures"] == 1
            and r["evidence"]["co_crystal_ligands"]]
    by_resolution = {}
    for row in rows:
        r = row["evidence"]["best_resolution_centi_angstrom"]
        if r is None:
            continue
        got = MODULE.score_structural_data(evidence_dict("structural_data", row["evidence"]))
        by_resolution.setdefault(r, set()).add(got["score"])
    scores = [min(by_resolution[r]) for r in sorted(by_resolution)]
    assert scores == sorted(scores, reverse=True), by_resolution
    assert by_resolution[0] == by_resolution[1] == by_resolution[249] == {20}
    assert by_resolution[9900] == {10}


def test_druggability_and_chemical_matter_cannot_reach_their_documented_maxima():
    """`druggabilityNeverReachesItsDocumentedMaximum`, against the real code.

    The SKILL.md rubric documents 20 points for each of the five dimensions, but
    druggability tops out at 16 (a tractable class plus the top ligand step) and
    chemical matter at 15. Filed `broken` in
    formal/invariants/target-validation-scorer.json: rescaling the rubric or the
    decision bands is a judgement about the method.
    """
    tops = {}
    for row in DIMENSION_ROWS:
        got = SCORERS[row["dimension"]](MODULE)(
            evidence_dict(row["dimension"], row["evidence"])
        )
        if got["score"] is not None:
            tops[row["dimension"]] = max(tops.get(row["dimension"], 0), got["score"])
    assert tops == {
        "disease_association": 20,
        "druggability": 16,
        "chemical_matter": 15,
        "clinical_precedent": 20,
        "structural_data": 20,
    }



RESULT_FIELDS = {
    "raw": lambda r: r["raw_score"],
    "penalty": lambda r: r["safety_penalty"],
    "adjusted": lambda r: r["adjusted_score"],
    "dimensions_scored": lambda r: r["coverage"]["dimensions_scored"],
    "score_denominator": lambda r: r["coverage"]["score_denominator"],
    "decision": lambda r: r["decision"],
}


def assess(row: dict):
    """`validate_target` on one profile, or None when it refuses the input."""
    try:
        return MODULE.validate_target(target_input(row))
    except MODULE.InputFieldError:
        return None


def test_python_matches_model_on_every_target_input():
    """Every figure `validate_target` reports, over all 3,146 target inputs.

    Every field of the decision, not a subset: the raw score, the penalty, the
    adjusted score, both coverage figures, the decision itself, and the refusal.
    """
    mismatches = []
    for row in TARGET_ROWS:
        got = assess(row)
        if row["outcome"] == "input_error":
            if got is not None:
                mismatches.append(f"{row_key(row)}: model refused, code reported {got['decision']}")
            continue
        if got is None:
            mismatches.append(f"{row_key(row)}: model reported, code refused")
            continue
        for field, read in RESULT_FIELDS.items():
            if read(got) != row[field]:
                mismatches.append(
                    f"{row_key(row)}: {field} model {row[field]} != code {read(got)}"
                )
        unscored = got["coverage"]["unscored_dimensions"]
        if len(unscored) != 5 - row["dimensions_scored"]:
            mismatches.append(
                f"{row_key(row)}: unscored_dimensions {unscored} does not match "
                f"{row['dimensions_scored']} of 5 scored"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_a_tier_is_given_exactly_when_every_dimension_was_scored():
    """`aTierIsGivenExactlyWhenEveryDimensionWasScored`, in the real code.

    2,882 of the 3,125 profiles withhold the tier and 243 publish one, so the
    gate is neither inert nor blanket caution.
    """
    profiles = TARGET_ROWS[:3125]
    withheld = [r for r in profiles if r["decision"] == "INSUFFICIENT_EVIDENCE"]
    published = [r for r in profiles if r["decision"] not in (None, "INSUFFICIENT_EVIDENCE")]
    assert (len(withheld), len(published)) == (2882, 243)
    for row in withheld:
        got = assess(row)
        assert got["decision"] == MODULE.NO_DECISION, row_key(row)
        assert got["coverage"]["dimensions_scored"] < 5, row_key(row)
        assert got["coverage"]["score_denominator"] != 100, row_key(row)


def test_the_withheld_tier_is_not_a_restatement_of_a_low_score():
    """`theWithheldTierIsNotAboutALowScore`: 2,640 of the withheld inputs have
    evidence in hand, and 4 would have been GO had the unqueried dimensions been
    scored as zeros against a denominator of 100."""
    profiles = TARGET_ROWS[:3125]
    with_evidence = [r for r in profiles
                     if r["decision"] == "INSUFFICIENT_EVIDENCE" and r["raw"] > 0]
    would_have_been_go = [r for r in profiles
                          if r["decision"] == "INSUFFICIENT_EVIDENCE" and r["raw"] >= 75]
    assert (len(with_evidence), len(would_have_been_go)) == (2640, 4)
    for row in would_have_been_go:
        got = assess(row)
        assert got["decision"] == MODULE.NO_DECISION, row_key(row)


def test_the_audit_finding_input_now_withholds_the_tier():
    """`theAuditFindingInputWithholdsTheTier`.

    formal/audits/scoring-and-statistics-skills.md finding 3: TGFBR1 with only
    the Open Targets query run printed `Raw score 20/100, Decision NO_GO` beside
    four dimensions shown as `N/A`. Four unqueried dimensions acted as zeros
    against a fixed denominator of 100.
    """
    got = MODULE.validate_target({
        "target": "TGFBR1",
        "disease": "idiopathic pulmonary fibrosis",
        "evidence": {"disease_association": {"overall_score": 0.72}},
    })
    assert got["raw_score"] == 20
    assert got["adjusted_score"] == 20
    assert got["decision"] == "INSUFFICIENT_EVIDENCE"
    assert got["coverage"] == {
        "dimensions_scored": 1,
        "dimensions_total": 5,
        "score_denominator": 20,
        "unscored_dimensions": ["druggability", "chemical_matter",
                                "clinical_precedent", "structural_data"],
    }
    assert "20 points of 100 assessable" in got["decision_meaning"]




def test_the_safety_penalty_never_raises_the_score():
    """`theSafetyPenaltyNeverRaisesTheScore`, over every accepted target input.

    9 of the 21 penalty inputs lower the adjusted score strictly and 3 are large
    enough for the clamp at zero to bite, so the rule is not vacuous.
    """
    lowered = clamped = 0
    for row in TARGET_ROWS:
        got = assess(row)
        if got is None:
            continue
        assert got["safety_penalty"] <= 0, row_key(row)
        assert 0 <= got["adjusted_score"] <= got["raw_score"], row_key(row)
        lowered += got["adjusted_score"] < got["raw_score"]
        clamped += got["adjusted_score"] == 0 and got["raw_score"] + got["safety_penalty"] < 0
    assert (lowered, clamped) == (9, 3)


def test_a_positive_safety_signal_is_refused():
    """`aPositiveSafetySignalIsRefused`: 6 of the 21 penalty inputs.

    A signal with `"penalty": 25` on a 91-point target used to give an adjusted
    score of 116 — above the top of the scale — and the tier GO.
    """
    refused = [r for r in TARGET_ROWS if r["outcome"] == "input_error"]
    assert len(refused) == 6
    for row in refused:
        assert any(p > 0 for p in row["safety_penalties"]), row_key(row)
        with pytest.raises(MODULE.InputFieldError, match="zero or negative"):
            MODULE.validate_target(target_input(row))


def test_the_positive_penalty_refusal_reaches_the_user_as_exit_two(tmp_path, capsys):
    """The refusal is an exit code with the field named, not a traceback."""
    path = tmp_path / "input.json"
    path.write_text(json.dumps({
        "target": "T",
        "evidence": {"safety_signals": [{"risk": "r", "penalty": 25}]},
    }), encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        MODULE.main(["--input", str(path), "--output", str(tmp_path / "out")])
    assert exc.value.code == 2
    assert "evidence.safety_signals.penalty" in capsys.readouterr().err
