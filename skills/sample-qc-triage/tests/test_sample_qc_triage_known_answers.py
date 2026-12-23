"""Known-answer tests for sample-qc-triage.

Every expectation here comes from outside the implementation: a published file-format
specification, the thresholds SKILL.md documents, or arithmetic done by hand. Each test
names its source in its docstring.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "sample_qc_triage.py"

HEADER = (
    "sample_id,batch,total_reads,mapped_pct,duplicate_pct,mitochondrial_pct,"
    "contamination_pct,complexity_score,expected_sex,observed_sex,fingerprint_match_pct"
)

# A row that clears every documented threshold, so any flag a test sees comes from the
# one field that test varies. Thresholds are the ones listed under
# "Algorithm / Methodology" in SKILL.md.
CLEAN = {
    "total_reads": 50_000_000,
    "mapped_pct": 96.0,
    "duplicate_pct": 12.0,
    "mitochondrial_pct": 4.0,
    "contamination_pct": 0.3,
    "complexity_score": 0.91,
    "expected_sex": "F",
    "observed_sex": "F",
    "fingerprint_match_pct": 99.8,
}


def load_module():
    spec = importlib.util.spec_from_file_location("sample_qc_triage", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(sample_id, **overrides):
    values = dict(CLEAN, **overrides)
    return ",".join(
        [sample_id, "A"]
        + [
            str(values[key])
            for key in (
                "total_reads",
                "mapped_pct",
                "duplicate_pct",
                "mitochondrial_pct",
                "contamination_pct",
                "complexity_score",
                "expected_sex",
                "observed_sex",
                "fingerprint_match_pct",
            )
        ]
    )


def _analyse(tmp_path, rows):
    """Write a cohort and score it. Read depth is held constant across rows unless a
    test varies it, so the read-depth rule cannot fire by accident."""
    module = load_module()
    path = tmp_path / "metrics.csv"
    path.write_text("\n".join([HEADER] + rows) + "\n", encoding="utf-8")
    return module.analyze_records(module.load_metrics(path))


def _issues(result, sample_id):
    for sample in result["samples"]:
        if sample["sample_id"] == sample_id:
            return sample["issues"]
    raise AssertionError(f"{sample_id} not in result")


# ── Sex concordance ───────────────────────────────────────────────────────────
# PLINK's PED/FAM specification fixes the numeric coding:
# "Sex (1=male; 2=female; other=unknown)" -- https://zzz.bwh.harvard.edu/plink/data.shtml
# The letter and word spellings (F/female, M/male, XX/XY) are the ordinary ones used in
# sequencing sample sheets. SKILL.md says the two labels are compared "after
# normalisation", so a pair that denotes the same sex must not be flagged.

CONCORDANT_PAIRS = [
    ("F", "female"),
    ("female", "F"),
    ("M", "male"),
    ("male", "M"),
    ("2", "F"),       # PLINK 2 = female
    ("1", "male"),    # PLINK 1 = male
    ("XX", "female"),
    ("XY", "M"),
    ("Female", "f"),
    (" M ", "male"),
]


@pytest.mark.parametrize("expected,observed", CONCORDANT_PAIRS)
def test_equivalent_sex_spellings_are_not_a_mismatch(tmp_path, expected, observed):
    """Two labels for the same sex are concordant, whatever the spelling.

    Source: PLINK PED/FAM sex coding, "Sex (1=male; 2=female; other=unknown)"
    (https://zzz.bwh.harvard.edu/plink/data.shtml), plus the F/M, female/male and
    XX/XY spellings used in sequencing sample sheets. A false sex_mismatch is the
    highest-priority flag this skill can raise and triggers a sample-swap
    investigation, so it must not fire on a spelling difference.
    """
    result = _analyse(tmp_path, [_row("S1", expected_sex=expected, observed_sex=observed)])
    assert "sex_mismatch" not in _issues(result, "S1")


DISCORDANT_PAIRS = [
    ("F", "male"),
    ("female", "M"),
    ("2", "1"),       # PLINK female vs male
    ("XX", "XY"),
    ("M", "female"),
]


@pytest.mark.parametrize("expected,observed", DISCORDANT_PAIRS)
def test_real_sex_discordance_is_flagged(tmp_path, expected, observed):
    """Normalisation must not swallow a genuine mismatch.

    Source: the same PLINK coding -- 1 and 2 are different sexes, and so are XX and XY.
    """
    result = _analyse(tmp_path, [_row("S1", expected_sex=expected, observed_sex=observed)])
    assert _issues(result, "S1") == ["sex_mismatch"]


@pytest.mark.parametrize("unknown", ["0", "-9", "unknown", "NA", "", "U"])
def test_unknown_sex_codes_are_not_compared(tmp_path, unknown):
    """An unknown sex code is absence of information, not a conflicting label.

    Source: PLINK PED/FAM, "other=unknown"; 0 and -9 are its unknown/missing codes
    (https://zzz.bwh.harvard.edu/plink/data.shtml).
    """
    result = _analyse(tmp_path, [_row("S1", expected_sex=unknown, observed_sex="F")])
    assert "sex_mismatch" not in _issues(result, "S1")
    result = _analyse(tmp_path, [_row("S2", expected_sex="M", observed_sex=unknown)])
    assert "sex_mismatch" not in _issues(result, "S2")


@settings(max_examples=200, deadline=None)
@given(
    sex=st.sampled_from(["F", "f", "female", "FEMALE", "2", "XX", "M", "m", "male", "1", "XY"]),
    pad_a=st.sampled_from(["", " ", "  "]),
    pad_b=st.sampled_from(["", " ", "\t"]),
)
def test_a_label_never_conflicts_with_itself(tmp_path_factory, sex, pad_a, pad_b):
    """Property: the same sex label, however padded or cased, never conflicts with itself."""
    tmp_path = tmp_path_factory.mktemp("selfsex")
    result = _analyse(
        tmp_path, [_row("S1", expected_sex=pad_a + sex, observed_sex=pad_b + sex.swapcase())]
    )
    assert "sex_mismatch" not in _issues(result, "S1")


# ── Documented thresholds, at and either side of the boundary ─────────────────
# Source for every expectation below: the thresholds listed under
# "Algorithm / Methodology" in skills/sample-qc-triage/SKILL.md. Each rule is written
# with a strict inequality, so a value exactly on the stated threshold must not fire.

@pytest.mark.parametrize(
    "field,value,expected_issue",
    [
        ("fingerprint_match_pct", 95.0, None),
        ("fingerprint_match_pct", 94.9, "identity_mismatch"),
        ("complexity_score", 0.60, None),
        ("complexity_score", 0.59, "low_complexity"),
        ("duplicate_pct", 35.0, None),
        ("duplicate_pct", 35.1, "low_complexity"),
        ("contamination_pct", 5.0, None),
        ("contamination_pct", 5.1, "contamination"),
        ("mitochondrial_pct", 15.0, None),
        ("mitochondrial_pct", 15.1, "batch_shift"),
    ],
)
def test_threshold_boundaries_match_the_documented_rules(tmp_path, field, value, expected_issue):
    """`< 95`, `< 0.60`, `> 35`, `> 5`, `> 15` as SKILL.md states them."""
    result = _analyse(tmp_path, [_row("S1", **{field: value})])
    issues = _issues(result, "S1")
    if expected_issue is None:
        assert issues == []
    else:
        assert expected_issue in issues


def test_read_depth_delta_pct_is_the_shortfall_against_the_cohort_median(tmp_path):
    """Hand arithmetic on the demo cohort's own numbers.

    Read counts 50, 48, 22, 51 and 15 million sort to 15, 22, 48, 50, 51, so the median
    is 48,000,000. For the 22,000,000-read sample,
    (22 - 48) / 48 * 100 = -54.1666..., which rounds to -54.17.
    """
    rows = [
        _row("S1", total_reads=50_000_000),
        _row("S2", total_reads=48_000_000),
        _row("S3", total_reads=22_000_000),
        _row("S4", total_reads=51_000_000),
        _row("S5", total_reads=15_000_000),
    ]
    result = _analyse(tmp_path, rows)
    assert result["summary"]["median_reads"] == 48_000_000
    deltas = {s["sample_id"]: s["read_depth_delta_pct"] for s in result["samples"]}
    assert deltas["S3"] == -54.17
    assert deltas["S2"] == 0.0
    assert deltas["S4"] == 6.25     # (51 - 48) / 48 * 100
    assert deltas["S5"] == -68.75   # (15 - 48) / 48 * 100


def test_mapping_below_80_is_a_batch_shift_not_only_a_mapping_drop(tmp_path):
    """SKILL.md rule 5: `mapped_pct < 80` is a batch shift."""
    result = _analyse(tmp_path, [_row("S1", mapped_pct=79.9)])
    assert "batch_shift" in _issues(result, "S1")


def test_dominant_issue_is_the_highest_priority_rule_that_fired(tmp_path):
    """SKILL.md lists the rules in priority order; sex_mismatch is rule 1."""
    result = _analyse(
        tmp_path,
        [_row("S1", expected_sex="F", observed_sex="male", contamination_pct=9.0,
              fingerprint_match_pct=80.0)],
    )
    sample = result["samples"][0]
    assert sample["dominant_issue"] == "sex_mismatch"
    assert set(sample["issues"]) >= {"sex_mismatch", "identity_mismatch", "contamination"}


# ── Error paths and promised outputs ──────────────────────────────────────────

def test_cli_refuses_a_cohort_with_no_rows_without_a_traceback(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text(HEADER + "\n", encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(empty), "--output", str(tmp_path / "o")],
        text=True, capture_output=True, check=False,
    )
    assert done.returncode == 2
    assert "no samples" in done.stderr.lower()
    assert "Traceback" not in done.stderr


def test_cli_writes_every_file_the_skill_promises(tmp_path):
    """SKILL.md's Output Structure section lists each of these."""
    metrics = tmp_path / "metrics.csv"
    metrics.write_text("\n".join([HEADER, _row("S1"), _row("S2", contamination_pct=9.0)]) + "\n",
                       encoding="utf-8")
    out = tmp_path / "out"
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(metrics), "--output", str(out)],
        text=True, capture_output=True, check=True,
    )
    for promised in (
        "report.md",
        "result.json",
        "tables/sample_flags.csv",
        "reproducibility/commands.sh",
        "reproducibility/environment.yml",
        "reproducibility/checksums.sha256",
    ):
        assert (out / promised).exists(), promised


def test_an_unreadable_sex_label_warns_instead_of_passing_in_silence(tmp_path):
    """A label the skill cannot read means the sex check did not happen.

    Source: PLINK treats an unrecognised sex code as unknown rather than as a sex
    (https://zzz.bwh.harvard.edu/plink/data.shtml), so such a sample cannot be
    compared -- but it must not read as a sample that passed the check.
    """
    metrics = tmp_path / "metrics.csv"
    metrics.write_text(
        "\n".join([HEADER, _row("S1", expected_sex="Maale", observed_sex="M"), _row("S2")]) + "\n",
        encoding="utf-8",
    )
    done = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(metrics), "--output", str(tmp_path / "o")],
        text=True, capture_output=True, check=True,
    )
    assert "S1" in done.stderr
    assert "not a recognised sex label" in done.stderr
    assert "S2" not in done.stderr
