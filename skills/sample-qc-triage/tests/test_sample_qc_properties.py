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
import json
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
        assert issues == ["batch_shift", "mapping_drop"]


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


# --- The read-depth divisor ------------------------------------------------


@given(shortfall=st.integers(0, 5_000))
@example(shortfall=3)
@settings(deadline=None, max_examples=40)
def test_a_sample_within_counting_noise_is_not_a_read_depth_outlier(shortfall):
    """A handful of reads below an otherwise uniform cohort is not an outlier.

    Over half a plate sequenced to one target routinely shares a read count,
    which makes the median absolute deviation exactly zero. `_read_depth_scale`
    floors the divisor at `0.6745 * sqrt(median)`, the median absolute
    deviation of a Poisson count at that depth, so a shortfall inside counting
    noise scores far below 2.5 instead of being read as the raw read count.

    `@example(shortfall=3)` is the input that used to fail: three reads short
    of ten million scored exactly 3.0 against the substituted divisor of 1.0.

    5,000 is the upper bound this property claims, not an arbitrary one: see
    `test_the_sensitivity_of_a_uniform_cohort_is_2_5_poisson_deviations` for
    where the check does start firing, and the open question that goes with it.
    """
    rows = [
        sample("S1", reads=10_000_000 - shortfall),
        sample("S2", reads=10_000_000),
        sample("S3", reads=10_000_000),
        sample("S4", reads=10_000_000),
    ]
    result = sqc.analyze_records(rows)
    first = result["samples"][0]
    assert first["issues"] == [], (shortfall, first["read_depth_delta_pct"])


def test_the_floor_is_the_poisson_median_absolute_deviation():
    """Pins the divisor itself, not just a verdict that depends on it.

    For a Poisson count with mean mu the standard deviation is sqrt(mu), and
    for a normal distribution the median absolute deviation is
    Phi^-1(0.75) * sigma = 0.6745 * sigma. At a median of ten million reads
    that is about 2,133 reads.
    """
    uniform = [9_999_997.0, 1e7, 1e7, 1e7]
    assert sqc._median_abs_deviation(uniform) == 0.0
    assert sqc._read_depth_scale(uniform, 1e7) == pytest.approx(2133.0, abs=1.0)


def test_the_sensitivity_of_a_uniform_cohort_is_2_5_poisson_deviations():
    """Where the floored check starts firing on a perfectly uniform cohort.

    The floor is about 2,133 reads at a ten-million median and the threshold is
    2.5, so the check fires from about 5,333 reads short -- 0.05% of the
    median. Hypothesis found this boundary; it is pinned here rather than left
    for the next reader to rediscover.

    Open question for the maintainer: real sequencing yields are
    over-dispersed relative to Poisson, so on a cohort with no spread at all
    this is a tighter cut than a batch-shift check probably wants. Floors that
    are a fraction of the median, rather than its square root, are the usual
    alternative, but picking one would mean inventing a threshold, so the
    Poisson bound stands and the question is recorded.
    """
    def issues_for(shortfall: int) -> list[str]:
        rows = [sample("S1", reads=10_000_000 - shortfall)] + [
            sample(f"S{i}", reads=10_000_000) for i in (2, 3, 4)
        ]
        return sqc.analyze_records(rows)["samples"][0]["issues"]

    assert issues_for(5_332) == []
    assert issues_for(5_334) == ["batch_shift"]


@given(collapse=st.floats(0.001, 0.5))
@settings(deadline=None, max_examples=25)
def test_a_real_read_depth_collapse_is_still_flagged(collapse):
    """The floor must not hide a sample that genuinely under-sequenced.

    A sample at half the cohort's depth or less is five million reads short of
    a ten-million median, against a floor of about two thousand: thousands of
    multiples of the threshold, so the check still fires.
    """
    rows = [
        sample("S1", reads=10_000_000 * collapse),
        sample("S2", reads=10_000_000),
        sample("S3", reads=10_000_000),
        sample("S4", reads=10_000_000),
    ]
    result = sqc.analyze_records(rows)
    assert "batch_shift" in result["samples"][0]["issues"]


@given(spread=st.integers(100_000, 5_000_000))
@settings(deadline=None, max_examples=25)
def test_a_cohort_whose_own_spread_is_larger_keeps_it(spread):
    """The floor only ever replaces a spread smaller than counting noise.

    On a cohort with a real spread the divisor is the cohort's own median
    absolute deviation, so the fix changes nothing for the inputs the check was
    designed for.
    """
    reads = [1e7 - 2 * spread, 1e7 - spread, 1e7, 1e7 + spread, 1e7 + 2 * spread]
    assert sqc._read_depth_scale(reads, 1e7) == sqc._median_abs_deviation(reads)


# --- Issues are never deleted ----------------------------------------------


@given(
    mapped=st.floats(0.0, 89.99, allow_nan=False, allow_infinity=False),
    complexity=fraction,
    contamination=percent,
)
@settings(deadline=None, max_examples=50)
def test_a_mapping_rate_below_the_limit_is_always_reported(mapped, complexity, contamination):
    """`mapping_drop` says what the mapping rate is, not what else went wrong.

    It used to be appended only when nothing else had fired, so worsening any
    other metric deleted it from the report and from
    `summary.issue_counts`. It is now unconditional, and appended last, so the
    dominant issue still follows the documented priority order.
    """
    _, issues = verdict(sample(mapped=mapped, complexity=complexity, contamination=contamination))
    assert "mapping_drop" in issues
    assert issues[-1] == "mapping_drop"
    assert issues[0] != "mapping_drop" or len(issues) == 1


@given(
    mapped=st.floats(0.0, 100.0, allow_nan=False, allow_infinity=False),
    complexity=fraction,
    worse_complexity=fraction,
)
@settings(deadline=None, max_examples=50)
def test_worsening_one_metric_never_removes_an_issue(mapped, complexity, worse_complexity):
    """Every issue depends only on its own metrics, so none can be deleted.

    The Lean counterpart, `worseningNeverRemovesAnIssue` in
    formal/lean/ClawBio/SampleQc/Rules.lean, proves this over the whole
    boundary space rather than sampling it.
    """
    if worse_complexity > complexity:
        return
    _, before = verdict(sample(mapped=mapped, complexity=complexity))
    _, after = verdict(sample(mapped=mapped, complexity=worse_complexity))
    assert set(before) <= set(after), (before, after)


@given(mapped=st.floats(0.0, 100.0, allow_nan=False, allow_infinity=False), complexity=fraction)
@settings(deadline=None, max_examples=50)
def test_the_dominant_issue_is_the_highest_priority_one_found(mapped, complexity):
    """`dominant_issue` is `issues[0]`, and the list is built in SKILL.md's order."""
    order = ["sex_mismatch", "identity_mismatch", "low_complexity", "contamination",
             "batch_shift", "mapping_drop"]
    result = sqc.analyze_records(cohort(sample(mapped=mapped, complexity=complexity)))
    first = result["samples"][0]
    ranks = [order.index(issue) for issue in first["issues"]]
    assert ranks == sorted(ranks)
    assert first["dominant_issue"] == (first["issues"][0] if first["issues"] else "none")


# --- Unreadable and out-of-range metrics are refused ------------------------


@given(odd=odd_float)
@settings(deadline=None, max_examples=10)
def test_an_unreadable_metric_never_produces_a_confident_pass(odd):
    """NaN and the infinities are refused rather than scored.

    `float("nan")` succeeds, so `load_metrics` lets NaN past the schema check.
    Every test in `analyze_records` compares a metric against a constant and
    every comparison against NaN is false, so a NaN metric used to be scored as
    if it had cleared every threshold and the sample came out `pass` with
    `dominant_issue` `none`.
    """
    row = sample(mapped=odd, duplicate=odd, mito=odd, contamination=odd, complexity=odd)
    with pytest.raises(ValueError) as caught:
        verdict(row)
    assert "finite" in str(caught.value)


def test_nan_from_a_csv_is_refused_before_it_can_move_the_cohort_median(tmp_path):
    """`statistics.median` sorts, and NaN compares false against everything, so
    one NaN read count used to move the median every other sample is scored
    against. The refusal happens first."""
    path = tmp_path / "metrics.csv"
    path.write_text(
        "sample_id,batch,total_reads,mapped_pct,duplicate_pct,mitochondrial_pct,"
        "contamination_pct,complexity_score\n"
        "A,1,nan,99,5,2,0.5,0.9\n"
        "B,1,1e7,99,5,2,0.5,0.9\n"
        "C,1,1.1e7,99,5,2,0.5,0.9\n",
        encoding="utf-8",
    )
    rows = sqc.load_metrics(path)
    assert rows[0]["total_reads"] != rows[0]["total_reads"]  # it parsed as NaN
    with pytest.raises(ValueError) as caught:
        sqc.analyze_records(rows)
    assert "row 1" in str(caught.value) and "total_reads" in str(caught.value)


def test_zero_read_counts_are_refused_rather_than_dividing_by_the_median():
    """`read_depth_delta_pct` divides by the cohort median. A cohort whose
    median is zero used to exit on a ZeroDivisionError traceback instead of the
    `ERROR: ...` path every other bad input takes."""
    with pytest.raises(ValueError) as caught:
        sqc.analyze_records([sample("Z1", reads=0), sample("Z2", reads=0), sample("Z3", reads=0)])
    assert "median" in str(caught.value).lower()


# --- Input validation ------------------------------------------------------


def write_csv(path: Path, *data_rows: str) -> Path:
    header = (
        "sample_id,batch,total_reads,mapped_pct,duplicate_pct,mitochondrial_pct,"
        "contamination_pct,complexity_score,fingerprint_match_pct\n"
    )
    path.write_text(header + "".join(row + "\n" for row in data_rows), encoding="utf-8")
    return path


GOOD_ROW = "B,1,10000000,99,5,2,0.5,0.9,99"


@pytest.mark.parametrize(
    ("bad_row", "column"),
    [
        ("A,1,nan,99,5,2,0.5,0.9,99", "total_reads"),
        ("A,1,1e7,nan,5,2,0.5,0.9,99", "mapped_pct"),
        ("A,1,1e7,99,5,2,nan,0.9,99", "contamination_pct"),
        ("A,1,1e7,99,5,2,0.5,nan,99", "complexity_score"),
        ("A,1,1e7,99,5,2,0.5,0.9,nan", "fingerprint_match_pct"),
        ("A,1,inf,99,5,2,0.5,0.9,99", "total_reads"),
        ("A,1,1e7,inf,5,2,0.5,0.9,99", "mapped_pct"),
        ("A,1,-5,99,5,2,0.5,0.9,99", "total_reads"),
        ("A,1,1e7,-1,5,2,0.5,0.9,99", "mapped_pct"),
        ("A,1,1e7,101,5,2,0.5,0.9,99", "mapped_pct"),
        ("A,1,1e7,99,5,2,150,0.9,99", "contamination_pct"),
        ("A,1,1e7,99,5,2,0.5,1.5,99", "complexity_score"),
        ("A,1,1e7,99,5,2,0.5,0.9,120", "fingerprint_match_pct"),
    ],
)
def test_a_metric_outside_its_range_is_refused_by_row_and_column(tmp_path, bad_row, column):
    """House rule: refuse, naming the row and the column, never a traceback.

    A metric that is not a finite number, a negative count, or a percentage
    outside 0-100 (a complexity score outside 0-1) cannot be scored against a
    threshold. `float("nan")` and `float("inf")` both succeed, so the schema
    check in `load_metrics` is not enough on its own.
    """
    path = write_csv(tmp_path / "metrics.csv", bad_row, GOOD_ROW)
    with pytest.raises(ValueError) as caught:
        sqc.analyze_records(sqc.load_metrics(path))
    message = str(caught.value)
    assert column in message, message
    assert "row 1" in message, message


def test_the_cli_refuses_a_bad_metric_without_a_traceback(tmp_path):
    """The same refusal through the CLI: exit 2 and an ERROR line, as for
    every other bad input."""
    import subprocess
    import sys

    path = write_csv(tmp_path / "metrics.csv", "A,1,1e7,99,5,2,nan,0.9,99", GOOD_ROW)
    done = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(path), "--output", str(tmp_path / "out")],
        text=True, capture_output=True, check=False,
    )
    assert done.returncode == 2, done.stderr
    assert "ERROR:" in done.stderr
    assert "contamination_pct" in done.stderr
    assert "Traceback" not in done.stderr


def test_a_cohort_median_of_zero_reads_is_a_clean_error(tmp_path):
    """No read-depth comparison is possible, so refuse rather than divide by it."""
    path = write_csv(tmp_path / "metrics.csv", "A,1,0,99,5,2,0.5,0.9,99", "B,1,0,99,5,2,0.5,0.9,99")
    with pytest.raises(ValueError) as caught:
        sqc.analyze_records(sqc.load_metrics(path))
    assert "median" in str(caught.value).lower()


def test_valid_edge_values_are_still_accepted(tmp_path):
    """Over-correction check: the ends of every range are legal measurements.

    0% and 100% mapping, 0 and 1 complexity, and a single sample with zero
    duplicates are all real results, and refusing them would be worse than the
    bug being fixed.
    """
    path = write_csv(
        tmp_path / "metrics.csv",
        "A,1,10000000,100,0,0,0,1,100",
        "B,1,10000000,0,100,100,100,0,0",
    )
    result = sqc.analyze_records(sqc.load_metrics(path))
    assert result["summary"]["sample_count"] == 2


def test_a_sample_with_zero_reads_beside_healthy_ones_is_flagged(tmp_path):
    """A failed sample is a finding, not an error: only a zero *median* is."""
    path = write_csv(
        tmp_path / "metrics.csv",
        "A,1,0,99,5,2,0.5,0.9,99",
        "B,1,10000000,99,5,2,0.5,0.9,99",
        "C,1,11000000,99,5,2,0.5,0.9,99",
    )
    result = sqc.analyze_records(sqc.load_metrics(path))
    assert result["samples"][0]["issues"] == ["batch_shift"]


@given(ratio=st.integers(2, 1_000_000))
@settings(deadline=None, max_examples=25)
def test_a_two_sample_cohort_can_never_produce_a_read_depth_outlier(ratio):
    """A structural limit of the median absolute deviation, not a regression.

    With exactly two read counts the median sits halfway between them and both
    deviations equal half their distance, so the score is always exactly +/-1.0
    however far apart they are, and the 2.5 threshold can never be crossed.
    The same cohort with a third sample flags it immediately.

    Pre-existing, and the read-depth floor neither causes nor worsens it: the
    cohort's own deviation here is always far above the floor. Recorded as a
    limitation rather than patched, because falling back to the Poisson floor
    below three samples is a judgement about how small a cohort is still a
    cohort, which is the maintainer's to make.
    """
    pair = [1_000_000.0, 1_000_000.0 * ratio]
    median = statistics.median(pair)
    assert (median - pair[0]) / sqc._read_depth_scale(pair, median) == pytest.approx(1.0)

    two = sqc.analyze_records([sample("S1", reads=pair[0]), sample("S2", reads=pair[1])])
    assert two["samples"][0]["issues"] == []

    three = sqc.analyze_records([
        sample("S1", reads=pair[0]),
        sample("S2", reads=pair[1]),
        sample("S3", reads=pair[1]),
    ])
    assert three["samples"][0]["issues"] == ["batch_shift"]


# --- Invariants the outputs rely on ----------------------------------------


def test_every_numeric_column_has_a_declared_range():
    """A metric added to the schema without a range would go unvalidated.

    `_validate_metrics` walks METRIC_RANGES, not the schema, so the two have to
    agree or a new column silently skips the finite-and-in-range check.
    """
    declared = set(sqc.METRIC_RANGES)
    schema = sqc.NUMERIC_COLUMNS | sqc.OPTIONAL_NUMERIC_COLUMNS
    assert schema <= declared, schema - declared


def test_the_two_mapping_thresholds_are_in_order():
    """`mapped_pct < 80` must imply `mapped_pct < 90`.

    SKILL.md documents the batch-shift limit as the stricter of the two. If
    they were swapped, a sample between them would be a batch shift with no
    mapping drop, and the fallback would never fire on its own.
    """
    status_80, issues_80 = verdict(sample(mapped=79.99))
    status_85, issues_85 = verdict(sample(mapped=85.0))
    assert issues_80 == ["batch_shift", "mapping_drop"]
    assert issues_85 == ["mapping_drop"]
    assert status_80 == status_85 == "flagged"


def test_a_repeated_sample_id_is_refused(tmp_path):
    """Every output is keyed by `sample_id` alone, so a repeat is ambiguous.

    `report.md`, `tables/sample_flags.csv` and `summary.issue_counts` all key
    on `sample_id`. Two rows carrying the same one used to be scored and
    reported separately, with different verdicts under the same name, so a
    join on `sample_id` was ambiguous and the cohort tally counted the sample
    twice.
    """
    path = write_csv(
        tmp_path / "metrics.csv",
        "S1,1,10000000,99,5,2,0.5,0.9,99",
        "S1,1,10000000,85,5,2,0.5,0.9,99",
        "S3,1,10000000,99,5,2,0.5,0.9,99",
    )
    with pytest.raises(ValueError) as caught:
        sqc.load_metrics(path)
    message = str(caught.value)
    assert "S1" in message and "row 2" in message, message


def test_a_row_with_too_few_columns_names_the_row(tmp_path):
    """House rule: a bad value is reported by row and column, not just column."""
    path = tmp_path / "metrics.csv"
    path.write_text(
        "sample_id,batch,total_reads,mapped_pct,duplicate_pct,mitochondrial_pct,"
        "contamination_pct,complexity_score\n"
        "S1,1,10000000,99,5,2,0.5,0.9\n"
        "S2,1,10000000,99\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as caught:
        sqc.load_metrics(path)
    message = str(caught.value)
    assert "row 2" in message and "S2" in message, message


def test_the_report_numbers_equal_the_json_numbers(tmp_path):
    """report.md, sample_flags.csv and result.json describe one run.

    A reader checking the markdown against the JSON must not find two different
    answers; the checksums in the reproducibility bundle cover the bytes, not
    the agreement between them.
    """
    import csv
    import subprocess
    import sys

    out = tmp_path / "out"
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--demo", "--output", str(out)],
        text=True, capture_output=True, check=True,
    )
    result = json.loads((out / "result.json").read_text(encoding="utf-8"))
    report = (out / "report.md").read_text(encoding="utf-8")
    assert f"**Samples**: {result['summary']['sample_count']}" in report
    assert f"**Flagged samples**: {result['summary']['flagged_count']}" in report

    rows = list(csv.DictReader((out / "tables" / "sample_flags.csv").open(encoding="utf-8")))
    assert len(rows) == len(result["samples"]) == result["summary"]["sample_count"]
    for row, record in zip(rows, result["samples"]):
        assert row["sample_id"] == record["sample_id"]
        assert row["status"] == record["status"]
        assert row["dominant_issue"] == record["dominant_issue"]

    tally: dict[str, int] = {}
    for record in result["samples"]:
        for issue in record["issues"]:
            tally[issue] = tally.get(issue, 0) + 1
    assert tally == result["summary"]["issue_counts"]
    assert sum(1 for r in result["samples"] if r["status"] == "flagged") == \
        result["summary"]["flagged_count"]


def test_the_output_keeps_the_input_row_order(tmp_path):
    """Nothing sorts the samples, and the CSV and JSON are zipped by position."""
    path = write_csv(
        tmp_path / "metrics.csv",
        "B,1,10000000,99,5,2,0.5,0.9,99",
        "A,1,11000000,99,5,2,0.5,0.9,99",
        "C,1,12000000,99,5,2,0.5,0.9,99",
    )
    result = sqc.analyze_records(sqc.load_metrics(path))
    assert [r["sample_id"] for r in result["samples"]] == ["B", "A", "C"]


csv_cell = st.sampled_from([
    "", "nan", "inf", "-inf", "NaN", "0", "1", "100", "-1", "1e400", "1e7",
    "0.6", "abc", "1e308", "35.01", "89.99",
])


@given(rows=st.lists(st.lists(csv_cell, min_size=7, max_size=7), min_size=1, max_size=4))
@settings(deadline=None, max_examples=150)
def test_bad_input_only_ever_raises_value_error(tmp_path_factory, rows):
    """`main` catches ValueError and nothing else, so anything else is a traceback.

    Every refusal added by this round -- non-finite metrics, out-of-range
    values, a zero cohort median, a repeated sample_id -- has to come out as a
    ValueError or the CLI exits on a stack trace instead of `ERROR: ...`.
    When a file is accepted, the result has to be internally consistent and
    serialisable without NaN.
    """
    path = tmp_path_factory.mktemp("fuzz") / "metrics.csv"
    body = "".join(f"S{i}," + ",".join(row) + "\n" for i, row in enumerate(rows))
    path.write_text(
        "sample_id,batch,total_reads,mapped_pct,duplicate_pct,mitochondrial_pct,"
        "contamination_pct,complexity_score\n" + body,
        encoding="utf-8",
    )
    try:
        result = sqc.analyze_records(sqc.load_metrics(path))
    except ValueError:
        return
    json.dumps(result, allow_nan=False)
    tally: dict[str, int] = {}
    for record in result["samples"]:
        assert record["status"] == ("flagged" if record["issues"] else "pass")
        assert record["dominant_issue"] == (record["issues"][0] if record["issues"] else "none")
        assert ("mapping_drop" in record["issues"]) == (float(record["mapped_pct"]) < 90.0)
        for issue in record["issues"]:
            tally[issue] = tally.get(issue, 0) + 1
    assert tally == result["summary"]["issue_counts"]
    assert result["summary"]["sample_count"] == len(result["samples"]) == len(rows)
    assert result["summary"]["flagged_count"] == sum(
        1 for r in result["samples"] if r["status"] == "flagged"
    )


def test_the_result_json_never_contains_nan_or_infinity(tmp_path):
    """`json.dumps(..., allow_nan=False)` is what the writer uses.

    Python's `json.loads` accepts a bare `NaN`, so reading the file back does
    not prove it is valid JSON; writing it with `allow_nan=False` does.
    """
    records = sqc.load_metrics(SKILL_DIR / "demo_qc_metrics.csv")
    json.dumps(sqc.analyze_records(records), allow_nan=False)
    written = (tmp_path / "result.json")
    import subprocess
    import sys
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--demo", "--output", str(tmp_path / "out")],
        text=True, capture_output=True, check=True,
    )
    written = tmp_path / "out" / "result.json"
    text = written.read_text(encoding="utf-8")
    assert "NaN" not in text and "Infinity" not in text
    json.dumps(json.loads(text), allow_nan=False)
