"""Answers from outside this code: textbook statistics, SciPy as an independent implementation,
Perseus's published method, and counts that can be read off the input files.

- The pooled two-sample t-test has n1 + n2 - 2 degrees of freedom (any statistics text; SciPy's
  `ttest_ind` with `equal_var=True` is used here as the independent implementation).
- Benjamini & Hochberg (1995): the adjusted value of the k-th smallest of m p-values is
  min over j >= k of (p_(j) m / j). For [0.01, 0.04, 0.03, 0.20] the sorted values give
  0.01x4/1 = 0.04, 0.03x4/2 = 0.06, 0.04x4/3 = 0.0533, 0.20x4/4 = 0.20, and the step-up minimum
  from the largest leaves [0.04, 0.0533, 0.0533, 0.20] in sorted order.
- The s0 "fudge factor" and its volcano-plot boundary are Tusher et al. 2001 (SAM) as used by
  Perseus (Tyanova et al. 2016); the false discovery rate of a call set made with it is estimated
  by permuting the sample labels, not by the alpha the boundary was drawn at
  (Giai Gianetto et al. 2016, PMID 27272648, on misuses of s0).
- The MaxQuant filter columns and their '+' marks are MaxQuant's own output format; the demo file
  `examples/test_proteinGroups.txt` is from Keilhauer et al. 2015 (PMID 25363814).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st
from scipy import stats

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from proteomics_de import (  # noqa: E402
    DEFAULT_MIN_VALID,
    _bh_fdr,
    _curve_threshold,
    count_valid_values,
    down_shift_imputation,
    load_protein_groups,
    parse_contrast,
    permutation_fdr,
    pooled_ttest_df,
    run_analysis,
    run_differential_expression,
)

EXAMPLES = SKILL_DIR / "examples"


def matrix_and_metadata(values: dict, n_each: int = 3) -> tuple:
    """A log2 matrix with `n_each` treated and `n_each` control samples."""
    columns = [f"T{i}" for i in range(n_each)] + [f"C{i}" for i in range(n_each)]
    frame = pd.DataFrame(values, index=columns).T
    metadata = pd.DataFrame(
        {"sample_id": columns, "group": ["treated"] * n_each + ["control"] * n_each}
    ).set_index("sample_id")
    return frame, metadata


# --- degrees of freedom -----------------------------------------------------------------------

@pytest.mark.parametrize("n_treat,n_ctrl,expected", [(3, 3, 4), (4, 4, 6), (5, 3, 6), (2, 2, 2)])
def test_pooled_degrees_of_freedom_come_from_the_design(n_treat, n_ctrl, expected):
    assert pooled_ttest_df(n_treat, n_ctrl) == expected


def test_the_t_test_df_follows_the_design_not_a_flag_default():
    """`--ttest-df` defaulted to 4 — "for 3 vs 3 replicates" — and the s0 curve was drawn at that
    df whatever the design was. A 5-vs-5 experiment has 8 degrees of freedom, not 4."""
    values = {f"P{i}": list(np.linspace(20, 21, 10)) for i in range(5)}
    matrix, metadata = matrix_and_metadata(values, n_each=5)
    result = run_differential_expression(matrix, metadata, "treated", "control")
    assert set(result["ttest_df"]) == {8}


def test_an_explicit_df_is_still_honoured():
    values = {f"P{i}": list(np.linspace(20, 21, 6)) for i in range(5)}
    matrix, metadata = matrix_and_metadata(values)
    result = run_differential_expression(matrix, metadata, "treated", "control", ttest_df=11)
    assert set(result["ttest_df"]) == {11}


# --- the test itself --------------------------------------------------------------------------

def test_p_values_match_scipys_pooled_t_test():
    """SciPy is the independent implementation; the p-value column must be its pooled result, the
    statistic the s0 curve is drawn for, not Welch's."""
    rng = np.random.default_rng(0)
    values = {f"P{i}": list(rng.normal(20, 0.5, 6)) for i in range(20)}
    matrix, metadata = matrix_and_metadata(values)
    result = run_differential_expression(matrix, metadata, "treated", "control").set_index("protein_id")
    expected = stats.ttest_ind(matrix[["T0", "T1", "T2"]], matrix[["C0", "C1", "C2"]],
                               axis=1, equal_var=True)
    expected_p = pd.Series(expected.pvalue, index=matrix.index)
    for protein in matrix.index:
        assert result.loc[protein, "pvalue"] == pytest.approx(expected_p[protein])


def test_log2_fold_change_is_the_difference_of_group_means():
    matrix, metadata = matrix_and_metadata({"P1": [21, 21, 21, 20, 20, 20]})
    result = run_differential_expression(matrix, metadata, "treated", "control")
    assert result.loc[0, "log2FoldChange"] == pytest.approx(1.0)
    assert result.loc[0, "mean_treatment"] == pytest.approx(21.0)


def test_identical_groups_are_not_significant():
    matrix, metadata = matrix_and_metadata({f"P{i}": [20, 20.1, 19.9, 20, 20.1, 19.9]
                                            for i in range(10)})
    result = run_differential_expression(matrix, metadata, "treated", "control")
    assert (result["regulation"] == "non significant").all()
    assert (result["padj"] > 0.05).all()


# --- Benjamini-Hochberg -----------------------------------------------------------------------

def test_bh_matches_the_hand_computed_values():
    """p = [0.01, 0.04, 0.03, 0.20], m = 4: adjusted = [0.04, 0.0533, 0.0533, 0.20] in the input's
    own order (see the module docstring for the arithmetic)."""
    adjusted = _bh_fdr(np.array([0.01, 0.04, 0.03, 0.20]))
    np.testing.assert_allclose(adjusted, [0.04, 0.16 / 3, 0.16 / 3, 0.20], rtol=1e-12)
    # The ordering of the inputs must not change the answer attached to each p-value.
    reordered = _bh_fdr(np.array([0.20, 0.03, 0.01, 0.04]))
    np.testing.assert_allclose(reordered, [0.20, 0.16 / 3, 0.04, 0.16 / 3], rtol=1e-12)


def test_bh_column_is_reported_per_protein_and_used_for_a_flag():
    """`regulation` comes from the s0 curve alone, so a protein could be called "upregulated" with
    an adjusted p-value of 0.9 and nothing said about it. `significant_bh` is now beside it."""
    rng = np.random.default_rng(1)
    values = {f"P{i}": list(rng.normal(20, 0.4, 6)) for i in range(50)}
    values["BIG"] = [25, 25.1, 24.9, 20, 20.1, 19.9]
    matrix, metadata = matrix_and_metadata(values)
    result = run_differential_expression(matrix, metadata, "treated", "control").set_index("protein_id")
    assert "significant_bh" in result.columns
    assert bool(result.loc["BIG", "significant_bh"]) is True
    assert result.loc["BIG", "regulation"] == "upregulated"


# --- the s0 curve and the permutation FDR -------------------------------------------------------

def test_the_curve_is_an_asymptote_at_the_fold_change_cut_off():
    """Below |log2FC| = ta x s0 nothing can be called, so the threshold there is infinite, and the
    threshold falls as the fold change grows."""
    ta = float(stats.t.ppf(0.975, df=4))
    s0 = 0.1
    thresholds = _curve_threshold(np.array([0.0, ta * s0 * 0.5, 1.0, 4.0]), ta, s0, 4)
    assert np.isinf(thresholds[0]) and np.isinf(thresholds[1])
    assert thresholds[2] > thresholds[3] > 0


def test_the_permutation_estimate_of_the_false_discovery_rate_is_high_for_pure_noise():
    """With no real difference, whatever the curve calls is false, so the estimate must be near 1,
    not the 0.05 that the alpha of the boundary would suggest."""
    rng = np.random.default_rng(3)
    values = {f"P{i}": list(rng.normal(20, 0.5, 6)) for i in range(300)}
    matrix, metadata = matrix_and_metadata(values)
    result = run_differential_expression(matrix, metadata, "treated", "control")
    n_called = int((result["regulation"] != "non significant").sum())
    assert n_called > 0, "pure noise should still cross a per-test boundary somewhere"
    estimate = permutation_fdr(
        matrix, metadata, "treated", "control",
        ta=float(stats.t.ppf(0.975, df=4)), s0=0.1, df=4, n_called=n_called, permutations=18,
    )
    assert estimate["estimated_fdr"] > 0.3


def test_the_real_grouping_is_left_out_of_the_null():
    """A 3-vs-3 design has C(6,3) = 20 label assignments. The real one and its mirror are excluded,
    and each remaining split gives the same two-sample statistic as its own mirror, so there are 9
    distinct tests; they are enumerated rather than sampled."""
    matrix, metadata = matrix_and_metadata({f"P{i}": [25, 25, 25, 20, 20, 20] for i in range(5)})
    estimate = permutation_fdr(matrix, metadata, "treated", "control",
                               ta=2.776, s0=0.1, df=4, n_called=5, permutations=250)
    assert estimate["permutations"] == 9 and estimate["exhaustive"] is True
    assert estimate["max_calls_under_permutation"] < 5


def test_permutations_can_be_switched_off_and_say_so():
    matrix, metadata = matrix_and_metadata({f"P{i}": [25, 25, 25, 20, 20, 20] for i in range(5)})
    estimate = permutation_fdr(matrix, metadata, "treated", "control",
                               ta=2.776, s0=0.1, df=4, n_called=5, permutations=0)
    assert estimate["estimated_fdr"] is None and "--permutations 0" in estimate["note"]


# --- missing values ----------------------------------------------------------------------------

def test_valid_values_are_counted_before_imputation():
    matrix, metadata = matrix_and_metadata({"P1": [20, np.nan, np.nan, 20, 21, 20.5]})
    counts = count_valid_values(matrix, metadata, "treated", "control")
    assert counts.loc["P1", "n_valid_treatment"] == 1
    assert counts.loc["P1", "n_valid_control"] == 3


def test_a_protein_measured_in_only_one_sample_is_flagged_as_imputation_driven():
    """Its fold change is one measurement against three numbers the imputer invented."""
    matrix, metadata = matrix_and_metadata({
        "ONESIDED": [20.0, np.nan, np.nan, 25.0, 25.1, 24.9],
        "BOTHSIDES": [20.0, 20.1, 19.9, 25.0, 25.1, 24.9],
    })
    counts = count_valid_values(matrix, metadata, "treated", "control")
    imputed = down_shift_imputation(matrix, seed=0)
    result = run_differential_expression(imputed, metadata, "treated", "control",
                                        valid_counts=counts).set_index("protein_id")
    assert bool(result.loc["ONESIDED", "imputation_driven"]) is True
    assert bool(result.loc["BOTHSIDES", "imputation_driven"]) is False


def test_imputation_fills_every_missing_value_from_the_down_shifted_distribution():
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(rng.normal(25, 2, (50, 6)))
    frame.iloc[0:10, 0] = np.nan
    imputed = down_shift_imputation(frame, down_shift=1.8, width=0.3, seed=1)
    assert imputed.notna().all().all()
    median, std = np.nanmedian(frame.to_numpy()), np.nanstd(frame.to_numpy())
    filled = imputed.to_numpy()[frame.isna().to_numpy()]
    assert filled.mean() == pytest.approx(median - 1.8 * std, abs=1.0)
    assert filled.std() == pytest.approx(0.3 * std, abs=0.5)


def test_imputation_is_reproducible_from_its_seed_and_differs_between_seeds():
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(rng.normal(24, 2, (10, 6)))
    frame = frame.mask(np.arange(60).reshape(10, 6) % 7 == 0)
    first = down_shift_imputation(frame, seed=5)
    assert first.equals(down_shift_imputation(frame, seed=5))
    assert not first.equals(down_shift_imputation(frame, seed=6))


def test_imputation_does_not_touch_a_measured_value():
    frame = pd.DataFrame({"a": [20.0, np.nan], "b": [21.0, 22.0]})
    imputed = down_shift_imputation(frame, seed=0)
    assert imputed.loc[0, "a"] == 20.0 and imputed.loc[1, "b"] == 22.0


# --- input handling ------------------------------------------------------------------------------

def test_maxquant_filtering_drops_exactly_the_marked_rows(tmp_path):
    """MaxQuant marks reverse hits, contaminants and site-only identifications with '+'."""
    path = tmp_path / "proteinGroups.txt"
    path.write_text(
        "Majority protein IDs\tLFQ intensity A\tLFQ intensity B\tReverse\t"
        "Only identified by site\tPotential contaminant\n"
        "KEEP1\t1000\t2000\t\t\t\n"
        "KEEP2\t1500\t2500\t\t\t\n"
        "REV\t1000\t2000\t+\t\t\n"
        "SITE\t1000\t2000\t\t+\t\n"
        "CONT\t1000\t2000\t\t\t+\n"
    )
    frame = load_protein_groups(path)
    assert sorted(frame.index) == ["KEEP1", "KEEP2"]
    assert list(frame.columns) == ["LFQ intensity A", "LFQ intensity B"]


def test_a_zero_intensity_is_treated_as_missing_not_as_a_measurement(tmp_path):
    """MaxQuant writes 0 for "not quantified"; log2(0) is -inf."""
    path = tmp_path / "proteinGroups.txt"
    path.write_text(
        "Majority protein IDs\tLFQ intensity A\tLFQ intensity B\tReverse\t"
        "Only identified by site\tPotential contaminant\n"
        "P1\t0\t2000\t\t\t\n"
        "P2\t1500\t2500\t\t\t\n"
    )
    frame = load_protein_groups(path)
    assert np.isnan(frame.loc["P1", "LFQ intensity A"])


def test_the_demo_file_has_the_protein_count_the_report_claims():
    """2,383 rows in, and the rows MaxQuant marked are countable from the file itself."""
    raw = pd.read_csv(EXAMPLES / "test_proteinGroups.txt", sep="\t", low_memory=False)
    assert raw.shape[0] == 2383
    # This file uses MaxQuant's older column name, `Contaminant`, which the loader must accept.
    assert "Contaminant" in raw.columns and "Potential contaminant" not in raw.columns
    marked = raw[(raw["Reverse"] == "+") | (raw["Only identified by site"] == "+")
                 | (raw["Contaminant"] == "+")]
    filtered = load_protein_groups(EXAMPLES / "test_proteinGroups.txt")
    assert filtered.shape[0] <= raw.shape[0] - len(marked)
    assert len(marked) == 92  # countable from the file: 2383 - 2291


def test_a_contrast_against_itself_is_refused():
    with pytest.raises(ValueError, match="itself"):
        parse_contrast("treated,treated")


# --- end to end ------------------------------------------------------------------------------

def test_demo_writes_a_result_json_with_the_numbers_in_the_report(tmp_path):
    """There was no result.json at all, which every ClawBio skill is supposed to write."""
    out = tmp_path / "run"
    summary = run_analysis(
        input_path=EXAMPLES / "test_proteinGroups.txt",
        input_type="maxquant",
        metadata_path=EXAMPLES / "test_metadata.csv",
        contrast="treated,control",
        output_dir=out,
    )
    payload = json.loads((out / "result.json").read_text())
    reported = payload["summary"] if "summary" in payload else payload
    report = (out / "report.md").read_text()

    assert reported["ttest_df"] == 4  # 3 vs 3 replicates
    assert reported["past_s0_curve"] == summary["significant_proteins"]
    assert f"Proteins past the s0 curve: {reported['past_s0_curve']}" in report
    assert "not** a false discovery rate" in report
    assert str(reported["resting_on_an_imputed_group"]) in report
    assert (out / "tables" / "de_results.csv").exists()
    assert (out / "tables" / "not_tested.csv").exists()


def test_the_checksums_cover_the_report_and_result_json(tmp_path):
    out = tmp_path / "run"
    run_analysis(
        input_path=EXAMPLES / "test_proteinGroups.txt", input_type="maxquant",
        metadata_path=EXAMPLES / "test_metadata.csv", contrast="treated,control",
        output_dir=out, permutations=0,
    )
    labels = [line.split("  ", 1)[1]
              for line in (out / "reproducibility" / "checksums.sha256").read_text().splitlines()]
    assert "report.md" in labels and "result.json" in labels


def test_the_whole_run_is_reproducible_from_the_seed(tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    for out in (first, second):
        run_analysis(
            input_path=EXAMPLES / "test_proteinGroups.txt", input_type="maxquant",
            metadata_path=EXAMPLES / "test_metadata.csv", contrast="treated,control",
            output_dir=out, seed=11, permutations=4,
        )
    assert (first / "tables" / "de_results.csv").read_text() == \
        (second / "tables" / "de_results.csv").read_text()


def test_demo_with_an_input_file_is_refused(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "proteomics_de.py"), "--demo",
         "--input", str(EXAMPLES / "test_proteinGroups.txt"),
         "--output", str(tmp_path / "out")],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0 and "--demo runs the bundled toy dataset" in proc.stderr


def test_an_out_of_range_fdr_is_refused(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "proteomics_de.py"), "--demo", "--fdr", "5",
         "--output", str(tmp_path / "out")],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0 and "--fdr must be between 0 and 1" in proc.stderr


def test_a_ttest_df_that_contradicts_the_design_warns(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "proteomics_de.py"), "--demo", "--ttest-df", "4000",
         "--permutations", "0", "--output", str(tmp_path / "out")],
        capture_output=True, text=True, check=True,
    )
    assert "contradicts this design" in proc.stderr


@settings(deadline=None, max_examples=20)
@given(
    treated=st.lists(st.floats(18, 30, allow_nan=False), min_size=3, max_size=3),
    control=st.lists(st.floats(18, 30, allow_nan=False), min_size=3, max_size=3),
)
def test_fold_change_and_p_value_stay_consistent(treated, control):
    matrix, metadata = matrix_and_metadata({"P1": treated + control})
    result = run_differential_expression(matrix, metadata, "treated", "control")
    assert result.loc[0, "log2FoldChange"] == pytest.approx(np.mean(treated) - np.mean(control))
    pvalue = result.loc[0, "pvalue"]
    assert np.isnan(pvalue) or 0.0 <= pvalue <= 1.0
    if result.loc[0, "regulation"] != "non significant":
        assert abs(result.loc[0, "log2FoldChange"]) > 0
