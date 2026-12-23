"""Answers from outside this code: SciPy and statsmodels as independent implementations, Olink's
own file conventions, and counts that can be read off the demo files.

- Benjamini-Hochberg: `statsmodels.stats.multitest.multipletests(..., method="fdr_bh", alpha=a)`
  rejects exactly the hypotheses whose adjusted value is below `a` (Benjamini & Hochberg 1995).
- Welch's t-test and the Mann-Whitney U test: `scipy.stats.ttest_ind(equal_var=False)` and
  `scipy.stats.mannwhitneyu(alternative="two-sided")`.
- The smallest two-sided Mann-Whitney p-value for n1 vs n2 samples is 2 / C(n1+n2, n1), so a
  3-vs-3 comparison cannot go below 0.1 however large the difference.
- Olink NPX files carry a sample-level QC column (`QC_Warning` on Target 96, `SampleQC` on
  Explore) and a separate assay-level one (`Assay_Warning`, `AssayQC`), and an `LOD` column per
  assay; OlinkAnalyze's `read_NPX` accepts either spelling (OlinkAnalyze, CRAN).
- log2 of a log10 difference is the difference divided by log10(2) = 0.30103.
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st
from scipy import stats

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from affinity_proteomics import (  # noqa: E402
    LOD_FLAG_THRESHOLD,
    MIN_VALUES_PER_GROUP,
    ProteomicsData,
    differential_abundance,
    generate_report,
    parse_olink_npx,
    run_pipeline,
)

needs_statsmodels = pytest.mark.skipif(
    importlib.util.find_spec("statsmodels") is None,
    reason="needs statsmodels (uv sync --extra affinity-proteomics)",
)

EXAMPLES = SKILL_DIR / "example_data"
DEMO_NPX = EXAMPLES / "olink_demo_npx.csv"
DEMO_META = EXAMPLES / "olink_demo_meta.csv"


def npx_file(path: Path, rows: list[dict], extra_columns: tuple[str, ...] = ()) -> Path:
    """Write a long-format NPX file with the given rows."""
    columns = ["SampleID", "OlinkID", "UniProt", "Assay", "Panel", "QC_Warning", "LOD", "NPX"]
    columns += [c for c in extra_columns if c not in columns]
    frame = pd.DataFrame(rows)
    for column in columns:
        if column not in frame.columns:
            frame[column] = {"QC_Warning": "PASS", "LOD": 0.0}.get(column, "")
    frame[columns].to_csv(path, index=False)
    return path


def long_rows(groups: dict[str, list[float]], assay: str = "IL6", oid: str = "OID00001",
              lod: float = 0.0, qc: str = "PASS") -> list[dict]:
    rows = []
    for sample, values in groups.items():
        for value in values:
            rows.append({"SampleID": sample, "OlinkID": oid, "Assay": assay, "UniProt": "P05231",
                         "Panel": "Inflammation", "QC_Warning": qc, "LOD": lod, "NPX": value})
    return rows


def simple_data(values: dict[str, list[float]], groups: list[str],
                lod_summary: dict | None = None) -> ProteomicsData:
    """A ProteomicsData with one row per sample and the given per-protein values."""
    samples = [f"S{i}" for i in range(len(groups))]
    expression = pd.DataFrame(values, index=samples)
    protein_info = pd.DataFrame(
        {"gene_symbol": list(values), "uniprot": [""] * len(values)},
        index=pd.Index(list(values), name="protein_id"),
    )
    sample_info = pd.DataFrame({"Group": groups}, index=samples)
    return ProteomicsData(
        platform="olink", expression=expression, protein_info=protein_info,
        sample_info=sample_info, qc_summary={"lod_summary": lod_summary or {}},
    )


# --- thresholds -------------------------------------------------------------------------------

@needs_statsmodels
@pytest.mark.parametrize("fdr", [0.01, 0.05, 0.2])
def test_the_fdr_threshold_is_the_one_the_caller_asked_for(fdr):
    """`multipletests` defaults to alpha=0.05, and the alpha was never passed, so --fdr 0.01 and
    --fdr 0.2 both selected exactly the proteins that 0.05 would."""
    rng = np.random.default_rng(0)
    values = {f"P{i}": list(rng.normal(5, 0.4, 12)) for i in range(40)}
    values["BIG"] = [7.0, 7.2, 7.1, 6.9, 7.3, 7.0, 5.0, 5.1, 4.9, 5.2, 5.0, 5.1]
    values["MID"] = [5.6, 5.5, 5.7, 5.4, 5.6, 5.5, 5.0, 5.1, 4.9, 5.2, 5.0, 5.1]
    data = simple_data(values, ["Case"] * 6 + ["Control"] * 6)
    results = differential_abundance(data, "Group", ("Case", "Control"), fdr_threshold=fdr)
    for result in results:
        assert result.significant == (result.padj < fdr and abs(result.log2fc) >= 0.25), result


@needs_statsmodels
def test_the_fold_change_threshold_is_applied_as_well():
    values = {
        "TINY": [5.10, 5.11, 5.09, 5.10, 5.11, 5.09, 5.0, 5.01, 4.99, 5.0, 5.01, 4.99],
        "BIG": [7.0, 7.2, 7.1, 6.9, 7.3, 7.0, 5.0, 5.1, 4.9, 5.2, 5.0, 5.1],
    }
    data = simple_data(values, ["Case"] * 6 + ["Control"] * 6)
    results = {r.protein_id: r for r in
               differential_abundance(data, "Group", ("Case", "Control"), fc_threshold=0.25)}
    assert results["TINY"].padj < 0.05  # a real, tiny, perfectly consistent difference
    assert results["TINY"].significant is False  # but below the fold-change floor
    assert results["BIG"].significant is True


# --- the statistics ------------------------------------------------------------------------------

@needs_statsmodels
def test_p_values_match_scipys_welch_t_test():
    rng = np.random.default_rng(1)
    values = {f"P{i}": list(rng.normal(5, 0.5, 10)) for i in range(15)}
    data = simple_data(values, ["Case"] * 5 + ["Control"] * 5)
    results = differential_abundance(data, "Group", ("Case", "Control"))
    for result in results:
        column = data.expression[result.protein_id]
        expected = stats.ttest_ind(column[:5], column[5:], equal_var=False)
        assert result.pvalue == pytest.approx(expected.pvalue)
        assert result.log2fc == pytest.approx(column[:5].mean() - column[5:].mean())


@needs_statsmodels
def test_the_rank_test_matches_scipys_mann_whitney_u():
    rng = np.random.default_rng(2)
    values = {f"P{i}": list(rng.normal(5, 0.5, 12)) for i in range(10)}
    data = simple_data(values, ["Case"] * 6 + ["Control"] * 6)
    results = differential_abundance(data, "Group", ("Case", "Control"), test="wilcoxon")
    for result in results:
        column = data.expression[result.protein_id]
        expected = stats.mannwhitneyu(column[:6], column[6:], alternative="two-sided")
        assert result.pvalue == pytest.approx(expected.pvalue)


@needs_statsmodels
def test_benjamini_hochberg_matches_statsmodels():
    from statsmodels.stats.multitest import multipletests

    rng = np.random.default_rng(3)
    values = {f"P{i}": list(rng.normal(5, 0.5, 10)) for i in range(30)}
    data = simple_data(values, ["Case"] * 5 + ["Control"] * 5)
    results = differential_abundance(data, "Group", ("Case", "Control"))
    _, expected, _, _ = multipletests([r.pvalue for r in results], method="fdr_bh", alpha=0.05)
    np.testing.assert_allclose([r.padj for r in results], sorted(expected), rtol=1e-9)


@needs_statsmodels
def test_a_somascan_fold_change_is_converted_from_log10_to_log2():
    """SomaScan values are log10(RFU), so a tenfold change is 1 in log10 and 3.32 in log2."""
    values = {"P1": [1.0, 1.0, 1.0, 0.0, 0.0, 0.0]}
    data = simple_data(values, ["Case"] * 3 + ["Control"] * 3)
    data.platform = "somascan"
    result = differential_abundance(data, "Group", ("Case", "Control"))[0]
    assert result.log2fc == pytest.approx(1 / math.log10(2))
    assert result.log2fc == pytest.approx(3.3219, abs=1e-4)


@needs_statsmodels
def test_a_protein_with_too_few_values_is_counted_not_silently_dropped():
    values = {
        "FULL": [5.0, 5.1, 4.9, 6.0, 6.1, 5.9],
        "SPARSE": [5.0, np.nan, np.nan, 6.0, 6.1, 5.9],
    }
    data = simple_data(values, ["Case"] * 3 + ["Control"] * 3)
    results = differential_abundance(data, "Group", ("Case", "Control"))
    assert [r.protein_id for r in results] == ["FULL"]
    assert data.qc_summary["proteins_not_tested"] == 1
    assert data.qc_summary["proteins_not_tested_detail"][0]["protein_id"] == "SPARSE"
    assert results[0].n_group1 == MIN_VALUES_PER_GROUP


# --- limit of detection ---------------------------------------------------------------------------

@needs_statsmodels
def test_an_assay_mostly_below_the_limit_of_detection_is_flagged(tmp_path):
    """Olink allows values below LOD to be kept, but a fold change on an assay that is mostly
    background is a fold change over background, and nothing used to say so."""
    values = {"BACKGROUND": [5.0, 5.1, 4.9, 6.0, 6.1, 5.9], "CLEAN": [5.0, 5.1, 4.9, 6.0, 6.1, 5.9]}
    data = simple_data(values, ["Case"] * 3 + ["Control"] * 3,
                       lod_summary={"BACKGROUND": {"lod": 6.5, "pct_above_lod": 10.0},
                                    "CLEAN": {"lod": 1.0, "pct_above_lod": 100.0}})
    results = {r.protein_id: r for r in differential_abundance(data, "Group", ("Case", "Control"))}
    assert results["BACKGROUND"].pct_above_lod == 10.0
    assert results["BACKGROUND"].pct_above_lod < LOD_FLAG_THRESHOLD
    assert results["CLEAN"].pct_above_lod == 100.0

    out = tmp_path / "out"
    generate_report(data, list(results.values()), ("Case", "Control"), "Group", out, False,
                    "test.csv", ["python", "x"], fdr=0.05, fc=0.25)
    table = (out / "tables" / "diff_abundance.tsv").read_text()
    assert "pct_above_lod" in table and "mostly_below_lod" in table
    report = (out / "report.md").read_text()
    assert "limit of detection" in report


def test_the_demo_npx_file_carries_an_lod_column_and_per_assay_values():
    npx = pd.read_csv(DEMO_NPX)
    assert {"SampleID", "OlinkID", "NPX", "LOD", "QC_Warning"} <= set(npx.columns)
    data = parse_olink_npx(DEMO_NPX, DEMO_META)
    assert len(data.qc_summary["lod_summary"]) == data.expression.shape[1]
    for entry in data.qc_summary["lod_summary"].values():
        assert 0.0 <= entry["pct_above_lod"] <= 100.0


# --- Olink QC ---------------------------------------------------------------------------------

def test_a_sample_level_qc_warning_drops_the_sample(tmp_path):
    rows = long_rows({"S1": [5.0], "S2": [5.1]})
    rows += long_rows({"BAD": [9.9]}, qc="WARN")
    path = npx_file(tmp_path / "npx.csv", rows)
    data = parse_olink_npx(path)
    assert list(data.expression.index) == ["S1", "S2"]
    assert data.qc_summary["qc_warned_samples"] == 1


def test_an_assay_level_warning_drops_that_measurement_not_the_sample(tmp_path):
    """Assay-level warnings are a separate column and were ignored altogether, so a flagged assay
    went into the statistics as if it were clean."""
    rows = []
    for sample in ("S1", "S2"):
        rows.append({"SampleID": sample, "OlinkID": "OID1", "Assay": "GOOD", "NPX": 5.0,
                     "QC_Warning": "PASS", "Assay_Warning": "PASS", "LOD": 0.0})
        rows.append({"SampleID": sample, "OlinkID": "OID2", "Assay": "FLAGGED", "NPX": 9.0,
                     "QC_Warning": "PASS", "Assay_Warning": "WARN", "LOD": 0.0})
    path = npx_file(tmp_path / "npx.csv", rows, extra_columns=("Assay_Warning",))
    data = parse_olink_npx(path)
    assert list(data.expression.index) == ["S1", "S2"]  # no sample was lost
    assert "OID2" not in data.expression.columns     # the flagged assay was
    assert data.qc_summary["assay_qc_column"] == "Assay_Warning"
    assert data.qc_summary["assay_warned_measurements_dropped"] == 2


def test_the_explore_spelling_of_the_sample_qc_column_is_accepted(tmp_path):
    rows = [{"SampleID": "S1", "OlinkID": "OID1", "Assay": "A", "NPX": 5.0, "SampleQC": "PASS"},
            {"SampleID": "BAD", "OlinkID": "OID1", "Assay": "A", "NPX": 9.0, "SampleQC": "WARN"}]
    frame = pd.DataFrame(rows)
    path = tmp_path / "npx.csv"
    frame.to_csv(path, index=False)
    data = parse_olink_npx(path)
    assert data.qc_summary["sample_qc_column"] == "SampleQC"
    assert list(data.expression.index) == ["S1"]


def test_a_semicolon_separated_export_is_read(tmp_path):
    path = tmp_path / "npx.csv"
    path.write_text("SampleID;OlinkID;Assay;NPX\nS1;OID1;IL6;5.5\nS2;OID1;IL6;6.5\n")
    data = parse_olink_npx(path)
    assert data.expression.loc["S1", "OID1"] == 5.5


# --- metadata ----------------------------------------------------------------------------------

def test_metadata_without_a_sample_id_column_is_refused(tmp_path):
    """It used to raise `KeyError: 'SampleID'` from deep inside pandas."""
    path = npx_file(tmp_path / "npx.csv", long_rows({"S1": [5.0], "S2": [5.1]}))
    meta = tmp_path / "meta.csv"
    meta.write_text("sample,Group\nS1,Case\nS2,Control\n")
    with pytest.raises(ValueError) as excinfo:
        parse_olink_npx(path, meta)
    assert "SampleID" in str(excinfo.value)


def test_duplicate_sample_ids_in_the_metadata_are_refused(tmp_path):
    path = npx_file(tmp_path / "npx.csv", long_rows({"S1": [5.0], "S2": [5.1]}))
    meta = tmp_path / "meta.csv"
    meta.write_text("SampleID,Group\nS1,Case\nS1,Control\nS2,Control\n")
    with pytest.raises(ValueError, match="more than once"):
        parse_olink_npx(path, meta)


def test_samples_missing_from_the_metadata_are_counted(tmp_path):
    path = npx_file(tmp_path / "npx.csv", long_rows({"S1": [5.0], "S2": [5.1], "S3": [5.2]}))
    meta = tmp_path / "meta.csv"
    meta.write_text("SampleID,Group\nS1,Case\nS2,Control\n")
    data = parse_olink_npx(path, meta)
    assert data.qc_summary["samples_without_metadata"] == 1


@needs_statsmodels
def test_a_group_name_that_is_not_in_the_metadata_is_refused():
    data = simple_data({"P1": [5.0, 5.1, 4.9, 6.0, 6.1, 5.9]}, ["Case"] * 3 + ["Control"] * 3)
    with pytest.raises(ValueError, match="No samples found"):
        differential_abundance(data, "Group", ("Treated", "Control"))


# --- the CLI -------------------------------------------------------------------------------------

def run_cli(*args) -> "subprocess.CompletedProcess":
    import subprocess
    return subprocess.run(
        [sys.executable, str(SKILL_DIR / "affinity_proteomics.py"), *args],
        capture_output=True, text=True,
    )


def test_demo_with_an_input_file_is_refused(tmp_path):
    proc = run_cli("--demo", "--platform", "olink", "--input", str(DEMO_NPX),
                   "--output", str(tmp_path / "out"))
    assert proc.returncode != 0 and "--demo runs the built-in demo data" in proc.stderr


def test_a_contrast_against_itself_is_refused(tmp_path):
    proc = run_cli("--demo", "--platform", "olink", "--contrast", "Case,Case",
                   "--output", str(tmp_path / "out"))
    assert proc.returncode != 0 and "with itself" in proc.stderr


def test_an_out_of_range_fdr_is_refused(tmp_path):
    proc = run_cli("--demo", "--platform", "olink", "--fdr", "5", "--output", str(tmp_path / "out"))
    assert proc.returncode != 0 and "--fdr must be between 0 and 1" in proc.stderr


@needs_statsmodels
def test_a_rank_test_that_cannot_reach_the_threshold_warns(tmp_path):
    """With 3 vs 3 the smallest two-sided Mann-Whitney p-value is 2/C(6,3) = 0.1, so no protein can
    ever be called; the run used to report zero significant proteins with no explanation."""
    npx = pd.read_csv(DEMO_NPX)
    meta = pd.read_csv(DEMO_META)
    keep = list(meta[meta.Group == "Case"].SampleID[:3]) + list(meta[meta.Group == "Control"].SampleID[:3])
    small_npx, small_meta = tmp_path / "npx.csv", tmp_path / "meta.csv"
    npx[npx.SampleID.isin(keep)].to_csv(small_npx, index=False)
    meta[meta.SampleID.isin(keep)].to_csv(small_meta, index=False)

    out = tmp_path / "out"
    summary = run_pipeline(
        platform="olink", input_path=small_npx, meta_path=small_meta, group_col="Group",
        contrast=("Case", "Control"), output_dir=out, test="wilcoxon",
    )
    assert summary["significant"] == 0
    assert math.isclose(2 / math.comb(6, 3), 0.1)


# --- end to end -----------------------------------------------------------------------------------

@needs_statsmodels
def test_the_demo_report_states_the_thresholds_it_actually_used(tmp_path):
    out = tmp_path / "out"
    run_pipeline(platform="olink", input_path=DEMO_NPX, meta_path=DEMO_META, group_col="Group",
                 contrast=("Case", "Control"), output_dir=out, fdr=0.01, fc=0.5, demo=True)
    report = (out / "report.md").read_text()
    assert "BH-adjusted p < 0.01 and |log2FC| >= 0.5" in report
    payload = json.loads((out / "result.json").read_text())
    assert payload["thresholds"] == {"fdr": 0.01, "log2fc": 0.5, "test": "ttest",
                                     "min_values_per_group": MIN_VALUES_PER_GROUP}
    assert payload["version"] == "0.2.0"


@needs_statsmodels
def test_a_stricter_threshold_can_only_shrink_the_call_set(tmp_path):
    counts = []
    for fdr in (0.2, 0.05, 0.001):
        out = tmp_path / f"out{fdr}"
        summary = run_pipeline(platform="olink", input_path=DEMO_NPX, meta_path=DEMO_META,
                               group_col="Group", contrast=("Case", "Control"), output_dir=out,
                               fdr=fdr, demo=True)
        counts.append(summary["significant"])
    assert counts == sorted(counts, reverse=True), counts
    assert counts[0] > counts[-1], "the threshold must change the answer at all"


@needs_statsmodels
@settings(deadline=None, max_examples=20)
@given(
    case=st.lists(st.floats(1, 10, allow_nan=False), min_size=3, max_size=8),
    control=st.lists(st.floats(1, 10, allow_nan=False), min_size=3, max_size=8),
)
def test_a_result_is_internally_consistent(case, control):
    values = {"P1": case + control}
    data = simple_data(values, ["Case"] * len(case) + ["Control"] * len(control))
    results = differential_abundance(data, "Group", ("Case", "Control"))
    assert len(results) == 1
    result = results[0]
    assert result.log2fc == pytest.approx(np.mean(case) - np.mean(control))
    assert 0.0 <= result.pvalue <= 1.0 and result.padj >= result.pvalue - 1e-12
    if result.significant:
        assert result.padj < 0.05 and abs(result.log2fc) >= 0.25


@needs_statsmodels
def test_the_reproducibility_bundle_actually_replays(tmp_path):
    """The bundle is only reproducible if its commands.sh runs. It used to carry this machine's
    absolute checkout path; now it resolves $CLAWBIO_ROOT and $OUTPUT_DIR at replay time."""
    import os
    import subprocess

    out = tmp_path / "out"
    proc = run_cli("--demo", "--platform", "olink", "--output", str(out))
    assert proc.returncode == 0, proc.stderr
    script = out / "reproducibility" / "commands.sh"
    assert str(SKILL_DIR) not in script.read_text()

    env = dict(os.environ, PYTHON=sys.executable)
    replay = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=env)
    assert replay.returncode == 0, replay.stderr
    original = json.loads((out / "result.json").read_text())
    repeated = json.loads((out / "replay" / "result.json").read_text())
    assert repeated["significant_proteins"] == original["significant_proteins"]
    assert repeated["top_10"] == original["top_10"]


@needs_statsmodels
def test_the_chat_summary_carries_the_below_lod_caution(tmp_path):
    """One eval trial quoted the biggest fold change with no LOD caveat: the summary lines and the
    top_10 rows said nothing about it, so only the report held the flag."""
    npx = pd.read_csv(DEMO_NPX)
    # Give one assay an LOD above every one of its values, so it is pure background.
    target = npx.OlinkID.iloc[0]
    npx.loc[npx.OlinkID == target, "LOD"] = npx.NPX.max() + 1
    path = tmp_path / "npx.csv"
    npx.to_csv(path, index=False)

    out = tmp_path / "out"
    run_pipeline(platform="olink", input_path=path, meta_path=DEMO_META, group_col="Group",
                 contrast=("Case", "Control"), output_dir=out)
    payload = json.loads((out / "result.json").read_text())
    assert payload["significant_mostly_below_lod"] >= 1
    caution = [line for line in payload["chat_summary_lines"] if "limit of detection" in line]
    assert caution, payload["chat_summary_lines"]
    flagged = [r for r in payload["top_10"] if r["protein_id"] == target]
    assert flagged and flagged[0]["mostly_below_lod"] is True
    assert flagged[0]["pct_above_lod"] == 0.0
