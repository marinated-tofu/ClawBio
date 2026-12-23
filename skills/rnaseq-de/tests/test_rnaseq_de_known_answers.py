"""Known-answer, property and error-path tests for rnaseq-de.

Expected values come from published examples, from definitions, or from arithmetic
on hand-built counts, never from this skill's own output.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st
from scipy import stats

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "rnaseq_de.py"
sys.path.insert(0, str(SKILL))

import rnaseq_de as rd  # noqa: E402

pytest.importorskip("pydeseq2")

SAMPLES = [f"s{i}" for i in range(1, 9)]
CONDITION = ["control"] * 4 + ["treated"] * 4
CONTRAST = "condition,treated,control"


def write_inputs(folder: Path, counts: pd.DataFrame, **columns) -> tuple[Path, Path]:
    counts.to_csv(folder / "counts.csv", index_label="gene")
    meta = {"sample_id": list(counts.columns), "condition": CONDITION, **columns}
    pd.DataFrame(meta).to_csv(folder / "metadata.csv", index=False)
    return folder / "counts.csv", folder / "metadata.csv"


def nb_counts(n_genes: int = 200, up: int = 20, down: int = 20, seed: int = 7) -> pd.DataFrame:
    """Negative-binomial counts with a planted 4-fold change; G0.. up, then down, rest flat."""
    rng = np.random.default_rng(seed)
    mean = rng.uniform(200, 2000, n_genes)
    lfc = np.zeros(n_genes)
    lfc[:up], lfc[up : up + down] = 2.0, -2.0
    treated = np.array([c == "treated" for c in CONDITION])
    mu = mean[:, None] * 2.0 ** (lfc[:, None] * treated)
    size = 1 / 0.02
    values = rng.negative_binomial(size, size / (size + mu))
    return pd.DataFrame(values, index=[f"G{i}" for i in range(n_genes)], columns=SAMPLES)


def run(folder: Path, counts: Path, metadata: Path, formula="~ condition", backend="pydeseq2", **kw):
    out = folder / "out"
    rd.run_analysis(counts, metadata, formula, CONTRAST, out, backend=backend, **kw)
    result = json.loads((out / "result.json").read_text())
    return pd.read_csv(out / "tables" / "de_results.csv").set_index("gene"), result, out


# --- statistics ---------------------------------------------------------------------------


def test_bh_worked_example_rejects_four_hypotheses():
    """Benjamini & Hochberg 1995, J R Stat Soc B 57:289-300, section 3 worked example.

    Fifteen p-values; the paper's procedure at q = 0.05 rejects the four smallest
    (Bonferroni rejects three). The fourth is 0.0095 * 15 / 4 = 0.035625.
    """
    p = np.array([0.0001, 0.0004, 0.0019, 0.0095, 0.0201, 0.0278, 0.0298, 0.0344,
                  0.0459, 0.3240, 0.4262, 0.5719, 0.6528, 0.7590, 1.0])
    adjusted = rd._bh_fdr(p)
    assert (adjusted < 0.05).sum() == 4
    assert adjusted[3] == pytest.approx(0.035625)
    assert adjusted[0] == pytest.approx(0.0015)


@settings(deadline=None)
@given(st.lists(st.floats(0, 1) | st.just(float("nan")), min_size=1, max_size=40))
@example([0.01, float("nan"), 0.04])
def test_bh_matches_scipy_and_keeps_missing_missing(values):
    """scipy.stats.false_discovery_control is an independent implementation of the same method."""
    p = np.array(values)
    adjusted = rd._bh_fdr(p)
    missing = np.isnan(p)
    assert np.isnan(adjusted[missing]).all()
    if (~missing).any():
        np.testing.assert_allclose(adjusted[~missing], stats.false_discovery_control(p[~missing]))


def test_simple_backend_is_welch_on_log2_cpm():
    """CPM = count / library size * 1e6; the p-value is scipy's Welch t-test on log2(CPM + 1)."""
    counts = nb_counts(30, 3, 3)
    meta = pd.DataFrame({"condition": CONDITION}, index=SAMPLES)
    got = rd.de_simple(counts, meta, "condition", "treated", "control").set_index("gene")
    log_cpm = np.log2(counts / counts.sum() * 1e6 + 1)
    welch = stats.ttest_ind(log_cpm.iloc[:, 4:], log_cpm.iloc[:, :4], axis=1, equal_var=False)
    np.testing.assert_allclose(got.loc[counts.index, "pvalue"], welch.pvalue, rtol=1e-6)
    expected_lfc = log_cpm.iloc[:, 4:].mean(axis=1) - log_cpm.iloc[:, :4].mean(axis=1)
    np.testing.assert_allclose(got.loc[counts.index, "log2FoldChange"], expected_lfc)


def test_gene_without_any_spread_gets_no_p_value():
    """With zero variance in both groups Welch's t is undefined (0 in the denominator)."""
    base = pd.DataFrame(
        {s: [100, 300, 600] if i < 4 else [200, 200, 600] for i, s in enumerate(SAMPLES)},
        index=["A", "B", "C"],
    )
    meta = pd.DataFrame({"condition": CONDITION}, index=SAMPLES)
    got = rd.de_simple(base, meta, "condition", "treated", "control")
    assert got["pvalue"].isna().all()
    assert got["padj"].isna().all()


@settings(deadline=None, max_examples=25)
@given(st.integers(2, 50), st.permutations(range(8)))
def test_sequencing_depth_and_sample_order_do_not_change_fold_change(depth, order):
    """CPM divides by library size, so scaling one sample's depth cancels exactly."""
    counts = nb_counts(20, 2, 2)
    meta = pd.DataFrame({"condition": CONDITION}, index=SAMPLES)
    before = rd.de_simple(counts, meta, "condition", "treated", "control").set_index("gene")
    deeper = counts.copy()
    deeper["s1"] *= depth
    names = [SAMPLES[i] for i in order]
    after = rd.de_simple(deeper[names], meta.loc[names], "condition", "treated", "control").set_index("gene")
    np.testing.assert_allclose(
        after.loc[before.index, "log2FoldChange"], before["log2FoldChange"], atol=1e-9
    )


def test_low_count_filter_by_hand():
    """--min-count 10 --min-samples 2 keeps a gene with at least two samples at 10 or more."""
    counts = pd.DataFrame(
        {"a": [10, 9, 50, 0], "b": [10, 9, 0, 11], "c": [0, 9, 0, 12]}, index=["k", "x", "y", "k2"]
    )
    assert list(rd.filter_low_counts(counts, 10, 2).index) == ["k", "k2"]


# --- DESeq2 backend: planted truth ----------------------------------------------------------


def test_planted_four_fold_changes_are_recovered_with_the_right_sign(tmp_path):
    """Counts simulated at log2FC +2 (G0-19), -2 (G20-39) and 0; the simulation is the truth."""
    de, result, _ = run(tmp_path, *write_inputs(tmp_path, nb_counts()))
    up, down, flat = de.loc[[f"G{i}" for i in range(20)]], de.loc[[f"G{i}" for i in range(20, 40)]], de.loc[[f"G{i}" for i in range(40, 200)]]
    assert (up["padj"] < 0.05).all() and (down["padj"] < 0.05).all()
    np.testing.assert_allclose(up["log2FoldChange"], 2.0, atol=0.5)
    np.testing.assert_allclose(down["log2FoldChange"], -2.0, atol=0.5)
    assert (flat["padj"] < 0.05).sum() <= 8
    assert result["summary"]["genes"]["up"] == 20
    assert result["summary"]["genes"]["down"] == 20
    assert result["summary"]["positive_log2fc_means"] == "higher in treated than in control"


def test_shrinkage_never_makes_a_fold_change_larger(tmp_path):
    """Zhu, Ibrahim & Love 2019 (Bioinformatics 35:2084): the prior pulls estimates to zero.

    By hand from demo_counts.csv, GeneC is 90 in control and 91.7 in treated (log2 ratio 0.03)
    and GeneA is 50 against 308 (log2 ratio 2.6). PyDESeq2 0.6.0's optimiser returned 1.47 and
    3.29 for them, and the skill published both.
    """
    de, result, _ = run(
        tmp_path, SKILL / "examples" / "demo_counts.csv", SKILL / "examples" / "demo_metadata.csv",
        "~ batch + condition",
    )
    assert abs(de.loc["GeneC", "log2FoldChange"]) < 0.3
    assert de.loc["GeneA", "log2FoldChange"] < 2.8
    assert result["summary"]["lfc_shrinkage_applied"] is False
    assert "away from zero" in result["summary"]["lfc_shrinkage_note"]


def test_one_failed_gene_keeps_its_unshrunk_estimate():
    shrunk = pd.Series([1.5, 0.9, 0.2, float("nan"), 0.0], index=list("abcde"))
    unshrunk = pd.Series([-0.1, 1.0, -0.4, 1.0, 0.01], index=list("abcde"))
    assert list(rd.failed_shrinkage(shrunk, unshrunk)) == [True, False, True, True, False]


def test_composition_shift_does_not_create_false_down_regulation(tmp_path):
    """Anders & Huber 2010, Genome Biol 11:R106: median-of-ratios size factors ignore a few
    very strong genes, while dividing by total counts makes every other gene look lower."""
    counts = nb_counts(200, 0, 0)
    counts.iloc[0, 4:] = 2_000_000
    counts.iloc[0, :4] = 1_000
    paths = write_inputs(tmp_path, counts)
    de, *_ = run(tmp_path, *paths)
    assert abs(de.drop("G0")["log2FoldChange_unshrunk"].median()) < 0.1


def test_batch_effect_is_removed_by_the_formula(tmp_path):
    """Batch B2 multiplies half the genes by 8. The design is balanced, so the planted
    condition effect (+2 on G0-19, 0 on G100-199) is still the truth."""
    counts = nb_counts(200, 20, 20)
    batch = ["B1", "B2"] * 4
    in_b2 = [s for s, b in zip(SAMPLES, batch) if b == "B2"]
    counts.loc["G100":, in_b2] *= 8
    de, result, _ = run(tmp_path, *write_inputs(tmp_path, counts, batch=batch), "~ batch + condition")
    assert (de.loc[[f"G{i}" for i in range(20)], "padj"] < 0.05).all()
    np.testing.assert_allclose(de.loc[[f"G{i}" for i in range(20)], "log2FoldChange_unshrunk"], 2.0, atol=0.6)
    assert (de.loc["G100":"G199", "padj"] < 0.05).sum() <= 5
    assert result["summary"]["effective_formula"] == "~ batch + condition"


def test_age_is_a_covariate_not_eight_categories(tmp_path):
    """One level per sample leaves no degrees of freedom; age is a measurement."""
    paths = write_inputs(tmp_path, nb_counts(), age=[31, 45, 52, 60, 33, 47, 50, 62])
    de, result, _ = run(tmp_path, *paths, "~ age + condition")
    np.testing.assert_allclose(de.loc["G0", "log2FoldChange"], 2.0, atol=0.5)
    assert any("'age' is numeric" in w for w in result["summary"]["warnings"])


@pytest.mark.parametrize(
    "values, expected",
    [
        ([1, 1, 2, 2, 1, 1, 2, 2], False),
        ([1, 2, 3, 4, 1, 2, 3, 4], False),
        ([31, 45, 52, 60, 33, 47, 50, 62], True),
        ([7.5, 8.0, 7.5, 8.0, 7.5, 8.0, 7.5, 8.0], True),
        (["B1", "B2"] * 4, False),
    ],
)
def test_batch_numbers_are_labels_and_measurements_are_continuous(values, expected):
    assert rd.is_continuous(pd.Series(values)) is expected


# --- inputs that must be refused -------------------------------------------------------------


def refusal(folder: Path, counts: pd.DataFrame, match: str, formula="~ condition", **columns):
    paths = write_inputs(folder, counts, **columns)
    for backend in ("simple", "pydeseq2"):
        with pytest.raises(ValueError, match=match):
            run(folder, *paths, formula, backend)
        assert not (folder / "out").exists(), "a refused run must leave no output folder"


def test_tpm_is_refused(tmp_path):
    """TPM sums to one million per sample by definition (Wagner et al. 2012, Theory Biosci 131:281)."""
    counts = nb_counts()
    refusal(tmp_path, counts / counts.sum() * 1e6, "TPM or CPM")


def test_rounded_tpm_is_refused(tmp_path):
    counts = nb_counts()
    refusal(tmp_path, (counts / counts.sum() * 1e6).round().astype(int), "TPM or CPM")


def test_log_scale_is_refused(tmp_path):
    """The old code rounded log2 values to integers and reported 'nothing significant'."""
    counts = nb_counts()
    refusal(tmp_path, np.log2(counts / counts.sum() * 1e6 + 1), "log-transformed")


def test_salmon_estimated_counts_are_accepted(tmp_path):
    """Estimated counts are fractional but keep unequal library sizes, unlike TPM."""
    counts = nb_counts() + 0.25
    de, result, _ = run(tmp_path, *write_inputs(tmp_path, counts))
    assert (de.loc["G0", "padj"]) < 0.05
    assert any("rounded to integers" in w for w in result["summary"]["warnings"])


def test_confounded_batch_is_refused_by_both_backends(tmp_path):
    """All controls in batch A, all treated in B: the design matrix has rank 2 with 3 columns."""
    refusal(tmp_path, nb_counts(), "confounded", "~ batch + condition", batch=["A"] * 4 + ["B"] * 4)


def test_contrast_factor_missing_from_formula_is_refused(tmp_path):
    refusal(tmp_path, nb_counts(), "not in the formula", "~ sex", sex=["M", "F"] * 4)


def test_blank_covariate_is_refused(tmp_path):
    refusal(tmp_path, nb_counts(), "blank for sample", "~ batch + condition",
            batch=["A", None, "A", "B", "A", "B", "A", "B"])


def test_sample_with_no_reads_is_named(tmp_path):
    counts = nb_counts()
    counts["s3"] = 0
    refusal(tmp_path, counts, "zero total counts: s3")


def test_duplicate_gene_rows_are_named(tmp_path):
    counts = nb_counts()
    refusal(tmp_path, pd.concat([counts, counts.iloc[[0]]]), "Duplicate gene identifiers: G0")


def test_duplicate_sample_rows_are_named(tmp_path):
    counts, meta = write_inputs(tmp_path, nb_counts())
    with meta.open("a") as handle:
        handle.write("s1,treated\n")
    with pytest.raises(ValueError, match="more than once: s1"):
        run(tmp_path, counts, meta)


def test_blank_count_is_not_read_as_zero(tmp_path):
    counts = nb_counts().astype(float)
    counts.iloc[3, 2] = np.nan
    refusal(tmp_path, counts, "a blank is not a zero")


def test_saturated_design_is_refused():
    """Four samples, four coefficients (intercept, two donor-pair terms, condition): no residual."""
    meta = pd.DataFrame(
        {"condition": ["c", "c", "t", "t"], "x": ["1", "2", "1", "2"], "y": ["p", "q", "q", "p"]}
    )
    with pytest.raises(ValueError, match="no residual degrees of freedom"):
        rd.check_design(meta, ["x", "y", "condition"], "condition")


@pytest.mark.parametrize("formula", ["~ genotype:condition", "~ genotype*condition", "~ 0 + condition"])
def test_interactions_are_refused_with_a_way_forward(formula):
    with pytest.raises(ValueError, match="only additive designs"):
        rd.parse_formula_terms(formula)


def test_same_level_twice_is_refused():
    with pytest.raises(ValueError, match="same level"):
        rd.parse_contrast("condition,treated,treated")


# --- warnings that must reach the reader ----------------------------------------------------


def test_simple_backend_says_it_ignored_the_batch(tmp_path):
    """Welch's t-test has no covariates, so a report headed '~ batch + condition' was false."""
    paths = write_inputs(tmp_path, nb_counts(), batch=["B1", "B2"] * 4)
    _, result, out = run(tmp_path, *paths, "~ batch + condition", "simple")
    assert result["summary"]["effective_formula"] == "~ condition"
    assert "NOT adjusted" in (out / "report.md").read_text()


def test_paired_donors_left_out_of_the_formula_are_flagged(tmp_path):
    paths = write_inputs(tmp_path, nb_counts(), donor=["D1", "D2", "D3", "D4"] * 2)
    _, result, _ = run(tmp_path, *paths, backend="simple")
    assert any("The design is paired: use '~ donor + condition'" in w for w in result["summary"]["warnings"])


def test_technical_replicates_are_flagged(tmp_path):
    paths = write_inputs(tmp_path, nb_counts(), donor=["D1", "D1", "D2", "D2", "D3", "D3", "D4", "D4"])
    _, result, _ = run(tmp_path, *paths, backend="simple")
    assert any("sum them" in w for w in result["summary"]["warnings"])


def test_filtered_genes_are_listed_not_lost(tmp_path):
    counts = nb_counts()
    counts.loc["LOWGENE"] = [1, 0, 0, 2, 0, 0, 1, 0]
    de, result, out = run(tmp_path, *write_inputs(tmp_path, counts), backend="simple")
    assert "LOWGENE" not in de.index
    removed = pd.read_csv(out / "tables" / "filtered_genes.csv")
    assert removed.to_dict("records") == [{"gene": "LOWGENE", "total_count": 4}]


# --- files and command line -----------------------------------------------------------------


def cli(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


def test_every_documented_output_exists_and_demo_is_labelled(tmp_path):
    out = tmp_path / "demo"
    done = cli("--demo", "--output", out)
    assert done.returncode == 0, done.stderr
    for name in (
        "report.md", "result.json", "figures/pca.png", "figures/volcano.png", "figures/ma_plot.png",
        "tables/qc_summary.csv", "tables/normalized_counts.csv", "tables/filtered_genes.csv",
        "tables/de_results.csv", "reproducibility/commands.sh", "reproducibility/environment.yml",
        "reproducibility/checksums.sha256",
    ):
        assert (out / name).stat().st_size > 0, name
    report = (out / "report.md").read_text()
    assert "Synthetic demo data" in report
    assert "not a medical device" in report


def test_commands_sh_replays_the_run(tmp_path):
    """The bundle's own script must give the same table; the old one hit the non-empty folder check."""
    counts, meta = write_inputs(tmp_path, nb_counts(40, 4, 4), batch=["B1", "B2"] * 4)
    run(tmp_path, counts, meta, "~ batch + condition", "simple")
    out = tmp_path / "out"
    done = subprocess.run(
        ["bash", str(out / "reproducibility" / "commands.sh")],
        capture_output=True, text=True, cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable, "CLAWBIO_ROOT": str(SKILL.parents[1])},
    )
    assert done.returncode == 0, done.stderr
    replayed = (out / "replay" / "tables" / "de_results.csv").read_bytes()
    assert replayed == (out / "tables" / "de_results.csv").read_bytes()


def test_cli_error_is_one_line_and_the_folder_can_be_reused(tmp_path):
    counts, meta = write_inputs(tmp_path, nb_counts(40, 4, 4))
    bad = cli("--counts", counts, "--metadata", meta, "--contrast", "condition,drug,control", "--output", tmp_path / "o")
    assert bad.returncode != 0
    assert bad.stderr.startswith("ERROR: Contrast numerator 'drug'")
    assert "Traceback" not in bad.stderr
    good = cli("--counts", counts, "--metadata", meta, "--backend", "simple", "--output", tmp_path / "o")
    assert good.returncode == 0, good.stderr


def test_existing_report_is_never_overwritten(tmp_path):
    (tmp_path / "o").mkdir()
    (tmp_path / "o" / "keep.txt").write_text("mine")
    done = cli("--demo", "--output", tmp_path / "o")
    assert done.returncode != 0 and "not empty" in done.stderr
    assert (tmp_path / "o" / "keep.txt").read_text() == "mine"
