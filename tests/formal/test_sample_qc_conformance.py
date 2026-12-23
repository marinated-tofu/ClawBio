"""Check sample-qc-triage against the Lean model of its triage logic.

formal/lean/ClawBio/SampleQc/ holds a Lean 4 mirror of how `analyze_records`
turns one sample's QC metrics into issues, a dominant issue and a
pass/flagged status, and `Rules.lean` proves the rules it must keep over every
input of that space with Lean's kernel — no `native_decide`.

This test replays each of the model's 31,104 inputs through the real
`analyze_records`, with a six-sample cohort built so that the sample under
test has exactly the read-depth z-like score the input names. A mismatch means
the model and the implementation have drifted. See formal/README.md.

Units: the model carries every metric as an Int in hundredths of its natural
unit (`mapped_pct` 80.00% is 8000, `complexity_score` 0.60 is 60) and the
read-depth score in tenths, so 2.5 is 25.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "sample-qc-triage" / "sample_qc_triage.py"
EXPECTED = ROOT / "formal" / "sample-qc" / "expected.generated.json"

_spec = importlib.util.spec_from_file_location("sample_qc_triage_formal", SKILL)
sqc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sqc)

_TABLE = json.loads(EXPECTED.read_text())
ROWS = [dict(zip(_TABLE["fields"], row)) for row in _TABLE["rows"]]

# The cohort the sample under test is dropped into. Five filler samples, each
# clear of every threshold, spread so that the cohort's median read count and
# its median absolute deviation are both fixed whatever the sixth sample is,
# as long as that sixth sample sits outside the spread.
CORE_READS = [1_000_000, 1_100_000, 1_200_000, 1_300_000, 1_400_000]
MAD = 150_000
LOW_MEDIAN = 1_150_000   # when the sample under test is at or below 1,000,000
HIGH_MEDIAN = 1_250_000  # when it is at or above 1,400,000

SEX_LABELS = {
    "absent": ("", ""),
    "unknown_label": ("unknown", "male"),
    "matched": ("male", "male"),
    "mismatched": ("male", "female"),
}


def total_reads_for(z_tenths: int) -> int:
    """A read count giving the sample under test exactly this z-like score.

    `analyze_records` computes `(read_median - total_reads) / read_mad`. With
    the cohort above, the median and MAD are fixed on either side of the
    spread, so the read count is a linear function of the target score. Only
    |z| >= 1.0 is reachable while keeping them fixed, which is why the model's
    `zValues` stops there; everything between is strictly below the only
    threshold, 2.5, and behaves like z = -1.0.
    """
    if z_tenths >= 10:
        reads = LOW_MEDIAN - z_tenths * (MAD // 10)
        assert reads <= 1_000_000, (z_tenths, reads)
        return reads
    if z_tenths <= -10:
        reads = HIGH_MEDIAN - z_tenths * (MAD // 10)
        assert reads >= 1_400_000, (z_tenths, reads)
        return reads
    raise AssertionError(f"z-like score {z_tenths / 10} is not realizable")


def filler(index: int, reads: int) -> dict:
    return {
        "sample_id": f"FILL{index}",
        "batch": "A",
        "total_reads": float(reads),
        "mapped_pct": 99.0,
        "duplicate_pct": 5.0,
        "mitochondrial_pct": 2.0,
        "contamination_pct": 0.5,
        "complexity_score": 0.9,
        "expected_sex": "male",
        "observed_sex": "male",
    }


def under_test(row: dict) -> dict:
    expected_sex, observed_sex = SEX_LABELS[row["sex"]]
    sample = {
        "sample_id": "UNDER_TEST",
        "batch": "A",
        "total_reads": float(total_reads_for(row["zTenths"])),
        "mapped_pct": row["mapped"] / 100.0,
        "duplicate_pct": row["duplicate"] / 100.0,
        "mitochondrial_pct": row["mito"] / 100.0,
        "contamination_pct": row["contamination"] / 100.0,
        "complexity_score": row["complexity"] / 100.0,
        "expected_sex": expected_sex,
        "observed_sex": observed_sex,
    }
    # The model's `none` is the column being missing or blank, which
    # `load_metrics` turns into the key not being in the row at all.
    if row["fingerprint"] is not None:
        sample["fingerprint_match_pct"] = row["fingerprint"] / 100.0
    return sample


def cohort(row: dict) -> list[dict]:
    return [under_test(row)] + [filler(i, reads) for i, reads in enumerate(CORE_READS)]


def test_the_cohort_realizes_every_read_depth_score():
    """Every `zValues` entry in the model is reachable by a real cohort.

    If this fails, `total_reads_for` and the model's `zValues` have drifted
    apart and the conformance below is testing a different read depth than the
    model claims.
    """
    for z in sorted({row["zTenths"] for row in ROWS}):
        sample = {"total_reads": float(total_reads_for(z))}
        reads = [sample["total_reads"]] + [float(r) for r in CORE_READS]
        import statistics

        median = statistics.median(reads)
        scale = sqc._read_depth_scale(reads, median)
        # The cohort's own deviation is well above the Poisson floor, so the
        # floor does not move these scores.
        assert scale == sqc._median_abs_deviation(reads) == MAD
        assert (median - sample["total_reads"]) / scale == pytest.approx(z / 10.0), z


@pytest.mark.parametrize("sex", sorted(SEX_LABELS))
def test_python_matches_model(sex):
    """`analyze_records` agrees with the model on every input.

    One test per sex-check outcome, each covering every fingerprint value,
    metric boundary and read-depth score, so a failure lists each input it
    disagrees on rather than only the first.
    """
    mismatches = []
    checked = 0
    for row in ROWS:
        if row["sex"] != sex:
            continue
        checked += 1
        result = sqc.analyze_records(cohort(row))
        got = result["samples"][0]
        want = (row["status"], row["dominant"], row["issues"])
        mine = (got["status"], got["dominant_issue"], got["issues"])
        if mine != want:
            mismatches.append(
                f"sex={row['sex']}/fp={row['fingerprint']}/cx={row['complexity']}"
                f"/dup={row['duplicate']}/con={row['contamination']}/map={row['mapped']}"
                f"/mito={row['mito']}/z={row['zTenths']}: model {want} != code {mine}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])
    # A loop that runs zero times reports no mismatches, so pin what it ran.
    assert checked == len(ROWS) // len(SEX_LABELS), checked


def test_the_whole_space_is_replayed():
    """Every input of the model's space is covered by the tests above."""
    assert len(ROWS) == 31_104
    assert sorted({row["sex"] for row in ROWS}) == sorted(SEX_LABELS)


def test_thresholds_land_on_the_documented_side():
    """SKILL.md's eight tests are strict, so the boundary value itself passes.

    The same claim as `thresholdsLandOnTheDocumentedSide` in
    formal/lean/ClawBio/SampleQc/Rules.lean, spelled out here in the natural
    units so that a reader of the test can check it against SKILL.md's
    "Algorithm / Methodology" without converting anything.
    """
    base = {"sex": "matched", "fingerprint": 9501, "complexity": 61, "duplicate": 3499,
            "contamination": 499, "mapped": 9001, "mito": 1499, "zTenths": -10}

    def issues_with(**overrides) -> list[str]:
        result = sqc.analyze_records(cohort({**base, **overrides}))
        return result["samples"][0]["issues"]

    assert issues_with() == []
    assert issues_with(complexity=60) == []           # complexity_score < 0.60
    assert issues_with(complexity=59) == ["low_complexity"]
    assert issues_with(duplicate=3500) == []          # duplicate_pct > 35
    assert issues_with(duplicate=3501) == ["low_complexity"]
    assert issues_with(contamination=500) == []       # contamination_pct > 5
    assert issues_with(contamination=501) == ["contamination"]
    assert issues_with(mito=1500) == []               # mitochondrial_pct > 15
    assert issues_with(mito=1501) == ["batch_shift"]
    assert issues_with(zTenths=25) == []              # MAD z-like score > 2.5
    assert issues_with(zTenths=26) == ["batch_shift"]
    assert issues_with(fingerprint=9500) == []        # fingerprint_match_pct < 95
    assert issues_with(fingerprint=9499) == ["identity_mismatch"]
    assert issues_with(mapped=9000) == []             # mapped_pct < 90, the fallback
    assert issues_with(mapped=8999) == ["mapping_drop"]
    assert issues_with(mapped=8000) == ["mapping_drop"]  # mapped_pct < 80
    assert issues_with(mapped=7999) == ["batch_shift", "mapping_drop"]


def test_a_sample_with_more_reads_than_the_median_is_not_an_outlier():
    """The read-depth test is one-sided, and in the documented direction.

    `(read_median - total_reads) / read_mad` only grows as a sample falls
    *below* the cohort median, so a sample with far more reads than its cohort
    is never flagged for a batch shift. Reading the subtraction the other way
    round would flag it, which is why the model enumerates a negative score.
    """
    row = {"sex": "matched", "fingerprint": None, "complexity": 61, "duplicate": 3499,
           "contamination": 499, "mapped": 9001, "mito": 1499, "zTenths": -10}
    result = sqc.analyze_records(cohort(row))
    assert result["samples"][0]["issues"] == []
    assert result["samples"][0]["read_depth_delta_pct"] > 0


def test_the_read_depth_floor_matches_the_lean_table(tmp_path):
    """Replays `readDepthFloors` and the two theorems that rest on it.

    formal/lean/ClawBio/SampleQc/Thresholds.lean carries the floor in whole
    reads at nine cohort depths, generated by
    formal/scripts/export_sample_qc.py from the skill's own
    NORMAL_MAD_PER_SIGMA. `threeReadsIsNeverADepthOutlier` and
    `halfDepthIsAlwaysADepthOutlier` are proved against that table; this runs
    the same two claims through the real `analyze_records` at the same depths,
    on a cohort uniform enough that its own median absolute deviation is zero
    and the floor is the whole divisor.
    """
    import re

    text = (ROOT / "formal" / "lean" / "ClawBio" / "SampleQc" / "Thresholds.lean").read_text()
    table = re.search(r"def readDepthFloors : List \(Int × Int\) :=\s*\n\s*\[(.+?)\]", text, re.S)
    assert table, "readDepthFloors is missing from the generated thresholds"
    pairs = [tuple(int(n) for n in m) for m in re.findall(r"\((\d+), (\d+)\)", table.group(1))]
    assert len(pairs) == 9, pairs

    def uniform_cohort(median: int, shortfall: int) -> list[dict]:
        rows = [filler(i, median) for i in range(4)]
        rows[0] = {**rows[0], "sample_id": "UNDER_TEST", "total_reads": float(median - shortfall)}
        return rows

    for median, floor_reads in pairs:
        uniform = [float(median)] * 4
        # The cohort's own deviation is zero, so the floor is the whole divisor.
        assert sqc._median_abs_deviation(uniform) == 0.0
        assert sqc._read_depth_scale(uniform, float(median)) == pytest.approx(floor_reads, abs=1.0)
        three = sqc.analyze_records(uniform_cohort(median, 3))
        assert three["samples"][0]["issues"] == [], (median, "three reads short")
        half = sqc.analyze_records(uniform_cohort(median, median // 2))
        assert "batch_shift" in half["samples"][0]["issues"], (median, "half depth")


@pytest.mark.parametrize(
    ("column", "value"),
    [("mapped_pct", float("nan")), ("contamination_pct", float("inf")),
     ("total_reads", -1.0), ("complexity_score", 2.0), ("duplicate_pct", 101.0)],
)
def test_a_value_outside_the_models_range_is_refused_not_scored(column, value):
    """The model's space is exactly the values `analyze_records` accepts.

    `everyEnumeratedValueIsInRange` proves every enumerated metric value is
    inside the documented range. This is the other half: a value outside it is
    refused by name, so nothing the model does not cover is silently scored.
    """
    row = {"sex": "matched", "fingerprint": None, "complexity": 61, "duplicate": 3499,
           "contamination": 499, "mapped": 9001, "mito": 1499, "zTenths": -10}
    rows = cohort(row)
    rows[0][column] = value
    with pytest.raises(ValueError) as caught:
        sqc.analyze_records(rows)
    assert column in str(caught.value) and "row 1" in str(caught.value)
