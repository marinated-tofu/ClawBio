"""Property tests for sample-qc-triage's scoring, and the defects they found.

AGENTS.md asks for a Hypothesis property alongside the example tests for code
that computes or converts, and lists the properties worth writing. Four of
them apply here:

* NaN, infinity and empty input never produce a confident result
* more evidence in one direction never moves the result the other way
* output does not depend on input order
* a metric exactly on its threshold lands on the documented side

The thresholds and the combining rule are also proved in Lean over every
boundary value, in formal/lean/ClawBio/SampleQc/; this file is the half of the
job that runs the real code, and the `xfail` tests below are the three places
where the real code and the rules part company. Each was found by running it,
not by reading it. Each is `strict=True`, so a fix turns the suite red and
sends someone to formal/lean/ClawBio/SampleQc/Findings.lean to retire the
finding.
"""

from __future__ import annotations

import importlib.util
import itertools
import statistics
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "sample_qc_triage.py"

_spec = importlib.util.spec_from_file_location("sample_qc_triage_properties", MODULE_PATH)
sqc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sqc)

# A cohort whose median read count and median absolute deviation stay put
# whatever the sample under test does, as long as it sits outside the spread.
CORE_READS = [1_000_000, 1_100_000, 1_200_000, 1_300_000, 1_400_000]
CLEAN_READS = 1_200_000


def sample(
    sample_id: str = "UNDER_TEST",
    reads: float = CLEAN_READS,
    mapped: float = 99.0,
    duplicate: float = 5.0,
    mito: float = 2.0,
    contamination: float = 0.5,
    complexity: float = 0.9,
    **extra: object,
) -> dict:
    row = {
        "sample_id": sample_id,
        "batch": "A",
        "total_reads": float(reads),
        "mapped_pct": mapped,
        "duplicate_pct": duplicate,
        "mitochondrial_pct": mito,
        "contamination_pct": contamination,
        "complexity_score": complexity,
    }
    row.update(extra)
    return row


def cohort(row: dict) -> list[dict]:
    return [row] + [sample(f"FILL{i}", reads=r) for i, r in enumerate(CORE_READS)]


def verdict(row: dict) -> tuple[str, list[str]]:
    result = sqc.analyze_records(cohort(row))
    first = result["samples"][0]
    return first["status"], list(first["issues"])


# Metric strategies, domain-shaped: percentages, and a complexity score in
# [0, 1]. Bounded floats never generate NaN or infinity, so those are added
# explicitly where they matter.
percent = st.floats(0.0, 100.0, allow_nan=False, allow_infinity=False)
fraction = st.floats(0.0, 1.0, allow_nan=False, allow_infinity=False)
odd_float = st.just(float("nan")) | st.just(float("inf")) | st.just(float("-inf"))


# --- Properties the code keeps --------------------------------------------


@given(mapped=percent, duplicate=percent, mito=percent, contamination=percent, complexity=fraction)
@settings(deadline=None)
def test_status_agrees_with_the_documented_thresholds(
    mapped, duplicate, mito, contamination, complexity
):
    """A sample is flagged exactly when one of SKILL.md's rules fires.

    SKILL.md's "Algorithm / Methodology" is the specification; this recomputes
    it from the same numbers and requires the same answer, so a threshold
    moving in the code without moving in the documentation shows up here.
    """
    row = sample(
        mapped=mapped, duplicate=duplicate, mito=mito,
        contamination=contamination, complexity=complexity,
    )
    status, _ = verdict(row)
    expected_flag = (
        complexity < 0.60
        or duplicate > 35.0
        or contamination > 5.0
        or mapped < 80.0
        or mito > 15.0
        or mapped < 90.0
    )
    assert (status == "flagged") == expected_flag


@given(value=percent | st.sampled_from([80.0, 90.0, 35.0, 15.0, 5.0, 95.0]))
@example(value=80.0)
@example(value=90.0)
@settings(deadline=None)
def test_a_metric_exactly_on_its_threshold_is_not_flagged_for_it(value):
    """Every one of SKILL.md's tests is strict, so the boundary itself passes.

    Checked on `mapped_pct`, which carries both of the two-sided thresholds
    and is where an off-by-one would be most expensive.
    """
    status, issues = verdict(sample(mapped=value))
    if value >= 90.0:
        assert (status, issues) == ("pass", [])
    elif value >= 80.0:
        assert issues == ["mapping_drop"]
    else:
        assert issues == ["batch_shift"]


@given(
    better=st.floats(80.0, 100.0, allow_nan=False, allow_infinity=False),
    worse=st.floats(0.0, 100.0, allow_nan=False, allow_infinity=False),
)
@settings(deadline=None)
def test_a_lower_mapping_rate_is_never_healthier(better, worse):
    """More evidence in one direction never moves the result the other way.

    The Lean counterpart is `worseMappedIsNeverHealthier`, which proves this
    over every boundary value rather than sampling it.
    """
    if worse > better:
        return
    good, _ = verdict(sample(mapped=better))
    bad, _ = verdict(sample(mapped=worse))
    assert not (good == "flagged" and bad == "pass")


@given(contamination=percent, complexity=fraction)
@settings(deadline=None)
def test_output_does_not_depend_on_input_order(contamination, complexity):
    """Reordering the rows reorders the report and nothing else.

    `analyze_records` derives the cohort median and MAD from every row, so a
    verdict does depend on the other samples; it must not depend on the order
    they arrive in.
    """
    rows = cohort(sample(contamination=contamination, complexity=complexity))
    answers = set()
    for permutation in itertools.islice(itertools.permutations(rows), 12):
        result = sqc.analyze_records(list(permutation))
        answers.add(
            tuple(sorted((s["sample_id"], tuple(s["issues"])) for s in result["samples"]))
        )
    assert len(answers) == 1


@given(reads=st.integers(1, 10_000_000))
@settings(deadline=None)
def test_a_sample_above_the_cohort_median_is_never_a_depth_outlier(reads):
    """The read-depth test is one-sided and in the documented direction.

    `(read_median - total_reads) / read_mad` grows only as a sample falls
    below the median. A sample with more reads than its cohort is never a
    batch-shift outlier on depth alone.
    """
    row = sample(reads=max(reads, 1_400_000))
    _, issues = verdict(row)
    assert "batch_shift" not in issues


# --- Defects, reproduced by running the code ------------------------------


@pytest.mark.xfail(strict=True, reason="FINDING 1: a zero median absolute deviation is replaced by 1.0, in reads, so a three-read shortfall is a z-like score of 3.0 and the sample is flagged batch_shift")
@given(shortfall=st.integers(3, 1000))
@settings(deadline=None, max_examples=25)
def test_an_identical_sample_is_not_a_read_depth_outlier(shortfall):
    """A sample a handful of reads below an otherwise uniform cohort.

    `_median_abs_deviation` ends in `or 1.0`. When over half the cohort shares
    a read count -- the ordinary case for a plate sequenced to one target --
    the true MAD is 0 and the divisor becomes the literal 1.0. `total_reads`
    is in reads, so the z-like score is the raw read shortfall and the 2.5
    threshold is three reads wide, at any depth.

    The report then contradicts itself: the same sample's
    `read_depth_delta_pct` rounds to -0.0.
    """
    rows = [
        sample("S1", reads=10_000_000 - shortfall),
        sample("S2", reads=10_000_000),
        sample("S3", reads=10_000_000),
        sample("S4", reads=10_000_000),
    ]
    result = sqc.analyze_records(rows)
    first = result["samples"][0]
    assert first["read_depth_delta_pct"] == pytest.approx(0.0, abs=0.01)
    assert first["issues"] == []


def test_the_degenerate_mad_substitution_is_what_does_it():
    """Pins the mechanism behind finding 1, separately from the verdict."""
    assert sqc._median_abs_deviation([9_999_997.0, 1e7, 1e7, 1e7]) == 1.0


@pytest.mark.xfail(strict=True, reason="FINDING 2: every IEEE comparison against NaN is false, so a sample whose metrics are all nan raises no issue and is reported pass")
@given(odd=odd_float)
@settings(deadline=None, max_examples=10)
def test_an_unreadable_metric_never_produces_a_confident_pass(odd):
    """`float("nan")` succeeds, so `load_metrics` lets NaN past the schema check.

    Every test in `analyze_records` compares a metric against a constant, and
    every comparison against NaN is false, so the sample raises nothing at all
    and the report says `pass` with `dominant_issue` `none`. A positive
    infinity is caught by the `>` tests and a negative one by the `<` tests;
    NaN is caught by neither.
    """
    row = sample(
        mapped=odd, duplicate=odd, mito=odd, contamination=odd, complexity=odd,
    )
    status, _ = verdict(row)
    assert status == "flagged"


def test_nan_reaches_analyze_records_through_the_csv(tmp_path):
    """Pins that a CSV really can carry NaN past `load_metrics`."""
    path = tmp_path / "metrics.csv"
    path.write_text(
        "sample_id,batch,total_reads,mapped_pct,duplicate_pct,mitochondrial_pct,"
        "contamination_pct,complexity_score\n"
        "A,1,nan,nan,nan,nan,nan,nan\n"
        "B,1,1e7,99,5,2,0.5,0.9\n"
        "C,1,1.1e7,99,5,2,0.5,0.9\n",
        encoding="utf-8",
    )
    rows = sqc.load_metrics(path)
    assert rows[0]["mapped_pct"] != rows[0]["mapped_pct"]  # it is NaN
    result = sqc.analyze_records(rows)
    assert result["samples"][0]["status"] == "pass"


@pytest.mark.xfail(strict=True, reason="FINDING 3: mapping_drop is appended only when nothing else fired, so worsening another metric deletes it from the report and from issue_counts")
@given(complexity=st.floats(0.0, 0.59, allow_nan=False, allow_infinity=False))
@settings(deadline=None, max_examples=25)
def test_worsening_one_metric_never_removes_an_issue(complexity):
    """A sample whose mapping rate is below 90% keeps saying so.

    With everything else clear, `mapped_pct` 85% is `["mapping_drop"]`. Drop
    the complexity score below 0.60 and the list becomes `["low_complexity"]`:
    the mapping rate has not changed, but the report no longer mentions it and
    `summary.issue_counts["mapping_drop"]` no longer counts it. The
    pass/flagged status is unaffected, so nothing is waved through; the
    reason is what is lost.
    """
    _, before = verdict(sample(mapped=85.0))
    _, after = verdict(sample(mapped=85.0, complexity=complexity))
    assert "mapping_drop" in before
    assert set(before) <= set(after)


def test_zero_read_counts_crash_instead_of_being_rejected():
    """A cohort whose median read count is zero raises ZeroDivisionError.

    `read_depth_delta_pct` divides by the cohort median with no guard, and
    `main` only catches `ValueError`, so the CLI exits on a traceback rather
    than the `ERROR: ...` path it uses for every other bad input. Recorded
    here as behaviour rather than as an `xfail`, because what the right answer
    is -- reject the input, or report a delta of zero -- is the skill owner's
    call.
    """
    with pytest.raises(ZeroDivisionError):
        sqc.analyze_records([sample("Z1", reads=0), sample("Z2", reads=0), sample("Z3", reads=0)])


def test_a_median_read_count_of_zero_is_reachable_from_a_valid_csv(tmp_path):
    """And `load_metrics` accepts the CSV that gets there."""
    path = tmp_path / "metrics.csv"
    path.write_text(
        "sample_id,batch,total_reads,mapped_pct,duplicate_pct,mitochondrial_pct,"
        "contamination_pct,complexity_score\n"
        "A,1,0,99,5,2,0.5,0.9\nB,1,0,99,5,2,0.5,0.9\n",
        encoding="utf-8",
    )
    rows = sqc.load_metrics(path)
    with pytest.raises(ZeroDivisionError):
        sqc.analyze_records(rows)


def test_statistics_median_tolerates_nan_silently():
    """Why finding 2 spreads: one NaN read count can move the cohort median.

    `statistics.median` sorts, and NaN compares false against everything, so
    the median it returns depends on where NaN happened to land. Every other
    sample's read-depth score is computed against that median.
    """
    with_nan = [float("nan"), 1e7, 1.1e7]
    assert statistics.median(with_nan) == 1e7
    assert statistics.median([1e7, float("nan"), 1.1e7]) == pytest.approx(float("nan"), nan_ok=True)
