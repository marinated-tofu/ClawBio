"""Check prs-abstain against the Lean model of its two decision functions.

formal/lean/ClawBio/PrsAbstain/ holds a Lean 4 mirror of

* `decide` — marker sufficiency, marker credibility, coordinates, a finite
  distance and the threshold, in that fixed order, and
* `gate_scores` — the four tiers that decide whether a percentile may be
  released,

and `Rules.lean` proves the rules they must keep over every input of both
spaces with Lean's kernel (plain `decide`, never `native_decide`).

This test replays all 1,280 `decide` inputs and all 240 `gate_scores` inputs
through the real functions and compares **every field** of the record they
return. A mismatch means the model and the implementation have drifted. See
formal/README.md.

Units: distances and thresholds cross into Lean as `Int`s in hundredths of a
PC unit, so 2.50 is 250. `math.dist` and `mean + k_sd * sd` are deliberately
not modelled (see `Decide.lean`'s header); the inputs below are built with a
single non-zero PC coordinate so that the distance is that coordinate exactly,
and `test_the_distance_is_exactly_the_coordinate` pins that before anything
else runs.
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "prs-abstain" / "prs_abstain.py"
EXPECTED = ROOT / "formal" / "prs-abstain" / "expected.generated.json"

_spec = importlib.util.spec_from_file_location("prs_abstain_formal", SKILL)
pa = importlib.util.module_from_spec(_spec)
# Registered before execution: the module defines dataclasses, and
# @dataclass looks its own module up in sys.modules.
sys.modules[_spec.name] = pa
_spec.loader.exec_module(pa)

_TABLE = json.loads(EXPECTED.read_text())
DECIDE_ROWS = [dict(zip(_TABLE["decide_fields"], row)) for row in _TABLE["decide_rows"]]
GATE_ROWS = [dict(zip(_TABLE["gate_fields"], row)) for row in _TABLE["gate_rows"]]

REFERENCE_POPULATION = "EUR"
CENTROID = [0.0, 0.0, 0.0, 0.0]


def calibration(threshold_hundredths: int) -> "pa.Calibration":
    """A calibration whose threshold is exactly the model's, to the cent.

    `decide` reads only `threshold`, `reference_population`, `centroid`,
    `mean`, `k_sd` and `sd`, the last three only to write the sentence it
    returns. The threshold is built as `hundredths / 100.0`, the same
    expression the coordinates below use, so the two are the same float and
    the comparison at the boundary is exact rather than approximate.
    """
    threshold = threshold_hundredths / 100.0
    return pa.Calibration(
        reference_population=REFERENCE_POPULATION,
        pcs_used=("PC1", "PC2", "PC3", "PC4"),
        centroid=list(CENTROID),
        n=100,
        mean=threshold / 4.0,
        sd=threshold / 4.0,
        k_sd=3.0,
        threshold=threshold,
        within_max=threshold / 2.0,
        nearest_other=threshold * 2.0,
    )


def coordinates(pcs):
    """The model's `PcState` as real PC coordinates."""
    if pcs == "absent":
        return None
    if pcs is None:  # PcState.nonFinite
        return [float("inf"), 0.0, 0.0, 0.0]
    return [pcs / 100.0, 0.0, 0.0, 0.0]


def test_the_distance_is_exactly_the_coordinate():
    """The abstraction the model rests on, checked against real arithmetic.

    `Decide.lean` models the distance as an `Int` in hundredths and says so.
    That is only a faithful abstraction of this test's inputs if
    `math.dist([d/100, 0, 0, 0], [0, 0, 0, 0])` is exactly `d/100`. If CPython
    ever stopped returning it exactly, every boundary row below would be
    testing a neighbouring distance instead, so it is pinned here.
    """
    for row in DECIDE_ROWS:
        pcs = row["pcs"]
        if not isinstance(pcs, int):
            continue
        assert pa._distance(coordinates(pcs), CENTROID) == pcs / 100.0, pcs
    # And the non-finite state really is non-finite.
    assert not math.isfinite(pa._distance(coordinates(None), CENTROID))


def test_decide_matches_the_model():
    """`decide` agrees with the model on every field, on all 1,280 inputs."""
    mismatches = []
    for row in DECIDE_ROWS:
        cal = calibration(row["threshold"])
        ind = pa.Individual(
            sample_id="UNDER_TEST",
            population="EUR" if row["markers"] is not None else None,
            pcs=coordinates(row["pcs"]),
            n_markers_shared=row["markers"],
        )
        got = pa.decide(ind, cal, min_markers=row["minMarkers"],
                        max_credible_markers=row["maxCredible"])
        want = (row["verdict"], row["cause"],
                None if row["distance"] is None else row["distance"] / 100.0)
        mine = (got.verdict, got.cause, got.distance)
        if mine != want:
            mismatches.append(f"{row}: model {want} != code {mine}")
        # The fields the model does not decide are still carried through.
        if (got.threshold, got.n_markers_shared) != (cal.threshold, row["markers"]):
            mismatches.append(f"{row}: carried fields differ ({got})")
        if not (got.reason and got.remedy):
            mismatches.append(f"{row}: a verdict with no reason or remedy")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_every_decide_input_is_replayed():
    assert len(DECIDE_ROWS) == 1280
    assert len({(r["minMarkers"], r["markers"], r["maxCredible"], str(r["pcs"]),
                 r["threshold"]) for r in DECIDE_ROWS}) == 1280


def test_every_verdict_and_cause_of_the_model_occurs():
    """The space reaches every branch, so no branch is modelled untested."""
    assert {r["verdict"] for r in DECIDE_ROWS} == {
        "REPORT", "REFUSE_UNDETERMINABLE", "REFUSE_DISTANT"}
    assert {r["cause"] for r in DECIDE_ROWS} == {
        None, "too_few_markers", "inflated_markers", "no_coordinates", "distance_not_finite"}


# ---------------------------------------------------------------------------
# gate_scores
# ---------------------------------------------------------------------------

PGS_ID = "PGS000123"
#: Each model reason tag, and the prefix of the sentence `gate_scores` writes
#: for it. The longest match wins, so the two "Reference provenance:" cases and
#: the two "Score integrity:" cases stay apart.
REASON_PREFIXES = [
    ("not_applicable", "Not applicable: "),
    ("integrity_unknown_id", "Score integrity: none of the supplied scoring files declares the id"),
    ("integrity_failed", "Score integrity: "),
    ("ancestry_gate", "Ancestry gate: "),
    ("provenance_curated",
     "Reference provenance: this is a ClawBio curated demonstration panel"),
    ("provenance_undeclared",
     "Reference provenance: this score does not declare a reference_population"),
    ("provenance_estimated",
     "Reference provenance: this score's reference distribution was estimated"),
    ("reference_mismatch", "Reference mismatch: "),
]

TRAITS = {True: "Type 2 diabetes", False: "Breast cancer"}
POPULATIONS = {"absent": None, "estimated": "estimated (allele freq)",
               "matching": REFERENCE_POPULATION, "other": "EAS"}


def classify(reason: str) -> str:
    """The model tag for one of `gate_scores`'s reason sentences."""
    for tag, prefix in REASON_PREFIXES:
        if reason.startswith(prefix):
            return tag
    raise AssertionError(f"unclassifiable withheld reason: {reason!r}")


def score_record(curated: bool, pop: str) -> dict:
    record = {
        "pgs_id": PGS_ID,
        "trait": None,  # filled by the caller
        "raw_score": 1.25,
        "variants_used": 8,
        "percentile": 93.4,
        "risk_category": "Elevated",
        "z_score": 1.51,
    }
    if POPULATIONS[pop] is not None:
        record["reference_population"] = POPULATIONS[pop]
    if curated:
        record["curated_demo_panel"] = True
    return record


def integrity_for(state: str) -> dict | None:
    """The `integrity` mapping `gate_scores` is given, per model state.

    `failed`, `passed_clean` and `passed_with_warning` are `IntegrityVerdict`s
    of the same shape `integrity_verdict` returns — see
    `test_a_failing_integrity_verdict_always_carries_a_reason`, which pins
    that shape against the real function.
    """
    if state == "not_supplied":
        return None
    if state == "unknown_id":
        return {"SOME-OTHER-ID": pa.IntegrityVerdict(passed=True, reasons=[], warnings=[])}
    if state == "failed":
        return {PGS_ID: pa.IntegrityVerdict(
            passed=False, reasons=["only 41.0% of this score's total effect weight was genotyped"],
            warnings=[])}
    if state == "passed_clean":
        return {PGS_ID: pa.IntegrityVerdict(passed=True, reasons=[], warnings=[])}
    if state == "passed_with_warning":
        return {PGS_ID: pa.IntegrityVerdict(
            passed=True, reasons=[],
            warnings=["Effective number of independent contributions is 4.0."])}
    raise AssertionError(state)


def test_gate_scores_matches_the_model():
    """`gate_scores` agrees with the model on every field, on all 240 inputs."""
    cal = calibration(250)
    mismatches = []
    for row in GATE_ROWS:
        decision = pa.Decision(
            sample_id="UNDER_TEST",
            verdict=row["verdict"],
            distance=None if row["verdict"] == "REFUSE_UNDETERMINABLE" else 1.0,
            threshold=cal.threshold,
            reason="reason", remedy="remedy",
            n_markers_shared=480,
            declared_population="EUR",
        )
        record = score_record(row["curated"], row["pop"])
        record["trait"] = TRAITS[row["applicable"]]
        gated = pa.gate_scores([record], decision, cal, sex=None,
                               integrity=integrity_for(row["integrity"]))
        assert len(gated) == 1
        got = gated[0]
        tags = [classify(r) for r in got["withheld_reasons"]]
        released = got["percentile"] is not None
        checks = {
            "reasons": (tags, row["reasons"]),
            "released": (released, row["released"]),
            "percentile": (got["percentile"], 93.4 if row["released"] else None),
            "risk_category": (got["risk_category"], "Elevated" if row["released"] else None),
            "z_score": (got["z_score"], 1.51 if row["released"] else None),
            "caveats": (len(got["caveats"]), row["caveats"]),
            "raw_score": (got["raw_score"], 1.25),
            "pgs_id": (got["pgs_id"], PGS_ID),
            "trait": (got["trait"], TRAITS[row["applicable"]]),
            "variants_used": (got["variants_used"], 8),
            "reference_population": (got["reference_population"], POPULATIONS[row["pop"]]),
            "weight_coverage": (got["weight_coverage"], None),
            "effective_n": (got["effective_n"], None),
            "af_shift_sd": (got["af_shift_sd"], None),
            "note_is_written": (bool(got["note"]), True),
        }
        for field, (mine, want) in checks.items():
            if mine != want:
                mismatches.append(f"{row} [{field}]: model {want!r} != code {mine!r}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_every_gate_input_is_replayed():
    assert len(GATE_ROWS) == 240
    assert sum(1 for r in GATE_ROWS if r["released"]) == 3


def test_a_released_note_names_the_reference_and_a_withheld_one_the_reasons():
    """The note is not modelled, but what it must not do is modelled here.

    A released score's note names the population its percentile is centred on;
    a withheld score's note repeats every withheld reason, so the refusal
    travels with the record rather than only in a field a renderer may drop.
    """
    cal = calibration(250)
    report = pa.Decision(sample_id="S", verdict="REPORT", distance=1.0, threshold=cal.threshold,
                         reason="r", remedy="r", n_markers_shared=480, declared_population="EUR")
    record = score_record(False, "matching")
    record["trait"] = "Type 2 diabetes"
    released = pa.gate_scores([record], report, cal, sex=None,
                              integrity={PGS_ID: pa.IntegrityVerdict(True, [], [])})[0]
    assert released["withheld_reasons"] == []
    assert REFERENCE_POPULATION in released["note"]

    refused = pa.Decision(sample_id="S", verdict="REFUSE_DISTANT", distance=9.0,
                          threshold=cal.threshold, reason="r", remedy="r",
                          n_markers_shared=480, declared_population="AFR")
    withheld = pa.gate_scores([record], refused, cal, sex=None,
                              integrity={PGS_ID: pa.IntegrityVerdict(True, [], [])})[0]
    assert withheld["withheld_reasons"]
    for reason in withheld["withheld_reasons"]:
        assert reason in withheld["note"]


def test_a_failing_integrity_verdict_always_carries_a_reason():
    """What the model's `Integrity.failed` state assumes, checked on the code.

    `gate_scores` reads `integ.reasons`, not `integ.passed`, so the model's
    claim that a failed verdict withholds the percentile rests on
    `integrity_verdict` never returning `passed=False` with an empty reason
    list. It sets `passed=not reasons`, and these are the three shapes the
    function can return.
    """
    audit = pa.ScoreAudit(pgs_id=PGS_ID, n_total=10, n_matched=4, weight_total=1.0,
                          weight_covered=0.41, weight_coverage=0.41, weight_at_risk=0.59,
                          top1_share=0.2, effective_n=40.0, palindromic_n=0,
                          palindromic_share=0.0)
    good = pa.ScoreAudit(**{**audit.__dict__, "weight_coverage": 0.99, "weight_at_risk": 0.01})
    for verdict in (pa.integrity_verdict(None),
                    pa.integrity_verdict(audit),
                    pa.integrity_verdict(good)):
        assert verdict.passed == (not verdict.reasons), verdict
    assert pa.integrity_verdict(audit).passed is False
    assert pa.integrity_verdict(good).passed is True


@pytest.mark.parametrize("trait,applicable", [("Type 2 diabetes", True), ("Breast cancer", False)])
def test_the_applicability_states_are_the_real_ones(trait, applicable):
    """The model's `applicable` flag is `check_applicability`'s own answer."""
    assert pa.check_applicability({"trait": trait}, None).applicable is applicable


@pytest.mark.parametrize("pop,expected", [
    ("absent", "provenance_undeclared"), ("estimated", "provenance_estimated"),
    ("matching", None), ("other", "reference_mismatch")])
def test_each_population_kind_is_the_branch_the_model_names(pop, expected):
    """`PopKind` really does partition what the provenance chain can see."""
    cal = calibration(250)
    decision = pa.Decision(sample_id="S", verdict="REPORT", distance=1.0,
                           threshold=cal.threshold, reason="r", remedy="r",
                           n_markers_shared=480, declared_population="EUR")
    record = score_record(False, pop)
    record["trait"] = "Type 2 diabetes"
    gated = pa.gate_scores([record], decision, cal, sex=None,
                           integrity={PGS_ID: pa.IntegrityVerdict(True, [], [])})[0]
    tags = [classify(r) for r in gated["withheld_reasons"]]
    assert tags == ([] if expected is None else [expected])
