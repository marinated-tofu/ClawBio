"""Known-answer, property and error-path tests for scrna-orchestrator.

Data are simulated with planted cell types, batches and effects, so the right answer is known
before the pipeline runs. Runs are in-process, because importing scanpy is slow.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

pytest.importorskip("scanpy")
from anndata import AnnData  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))

import scrna_orchestrator as so  # noqa: E402

N_GENES = 200


def simulate(per_type: int = 80, types: int = 3, seed: int = 0) -> AnnData:
    """Poisson counts. Type T0 has genes G0-G9 raised, T1 has G10-G19, T2 has G20-G29. MT-1 to MT-3 are low."""
    rng = np.random.default_rng(seed)
    base = rng.gamma(2, 1.0, N_GENES)
    base[-3:] = 1.0
    blocks, labels = [], []
    for kind in range(types):
        rate = base.copy()
        rate[kind * 10 : kind * 10 + 10] += 12
        blocks.append(rng.poisson(rate, (per_type, N_GENES)))
        labels += [f"T{kind}"] * per_type
    genes = [f"G{i}" for i in range(N_GENES - 3)] + ["MT-1", "MT-2", "MT-3"]
    cells = [f"c{i}" for i in range(per_type * types)]
    return AnnData(np.vstack(blocks).astype("float32"), obs=pd.DataFrame({"truth": labels}, index=cells), var=pd.DataFrame(index=genes))


def run(folder: Path, adata: AnnData, monkeypatch, *flags: str):
    adata.write_h5ad(folder / "in.h5ad")
    argv = ["x", "--input", str(folder / "in.h5ad"), "--output", str(folder / "out"), "--min-genes", "10", *flags]
    monkeypatch.setattr(sys, "argv", argv)
    so.run_pipeline(so.parse_args())
    out = folder / "out"
    return out, json.loads((out / "result.json").read_text())


# --- planted answers ---------------------------------------------------------


def test_planted_cell_types_and_their_markers_are_found(tmp_path, monkeypatch):
    """Three planted types of 80 cells. Each cluster's top ten markers are exactly the ten genes raised in one type."""
    out, result = run(tmp_path, simulate(), monkeypatch)
    assert result["summary"]["n_clusters"] == 3
    sizes = pd.read_csv(out / "tables" / "cluster_summary.csv")["n_cells"]
    assert sorted(sizes) == [80, 80, 80]
    markers = pd.read_csv(out / "tables" / "markers_top.csv")
    found = {frozenset(part["names"]) for _, part in markers.groupby("cluster")}
    assert found == {frozenset(f"G{i}" for i in range(k, k + 10)) for k in (0, 10, 20)}
    assert markers["significant"].all()


def test_contrast_lists_genes_of_both_groups_with_the_right_direction(tmp_path, monkeypatch):
    """G50-G54 are raised fourfold in ctrl and G60-G64 in stim. Version 0.1.0 listed only genes higher in the first group."""
    adata = simulate(types=1, per_type=300)
    rng = np.random.default_rng(3)
    condition = np.array(["ctrl", "stim"] * 150)
    X = np.asarray(adata.X)
    X[:, 50:55] = rng.poisson(np.where(condition == "ctrl", 80, 20)[:, None], (300, 5))
    X[:, 60:65] = rng.poisson(np.where(condition == "stim", 80, 20)[:, None], (300, 5))
    adata.X = X
    adata.obs["condition"] = condition
    out, result = run(tmp_path, adata, monkeypatch, "--contrast-groupby", "condition", "--contrast-top-genes", "10")
    top = pd.read_csv(out / "tables" / "contrastive_markers_top.csv").set_index("names")
    assert set(top.index) == {f"G{i}" for i in [*range(50, 55), *range(60, 65)]}
    assert set(top.loc[[f"G{i}" for i in range(50, 55)], "higher_in"]) == {"ctrl"}
    assert set(top.loc[[f"G{i}" for i in range(60, 65)], "higher_in"]) == {"stim"}
    np.testing.assert_allclose(top.loc[[f"G{i}" for i in range(50, 55)], "logfoldchanges"], 2, atol=0.25)
    row = result["data"]["contrasts"]["dataset"]["comparisons"][0]
    assert set(row["top_higher_in_group1"]) == {f"G{i}" for i in range(50, 55)}
    assert set(row["top_higher_in_group2"]) == {f"G{i}" for i in range(60, 65)}


def test_contrast_without_a_difference_names_no_gene(tmp_path, monkeypatch):
    """Labels are shuffled at random, so no gene differs. The report used to list ten "top contrastive marker genes"."""
    adata = simulate()
    adata.obs["condition"] = np.random.default_rng(1).permutation(["ctrl", "stim"] * 120)
    out, result = run(tmp_path, adata, monkeypatch, "--contrast-groupby", "condition")
    summary = result["data"]["contrasts"]["dataset"]
    assert summary["top_gene_names"] == []
    assert summary["comparisons"][0]["n_higher_in_group1"] == summary["comparisons"][0]["n_higher_in_group2"] == 0
    assert "0 higher in ctrl; 0 higher in stim" in (out / "report.md").read_text()


# --- replicates (Squair et al. 2021, Nature Communications 12:5692) ----------


def donors(adata: AnnData) -> AnnData:
    """Four donors, two per condition, with donor-to-donor differences and no condition effect."""
    rng = np.random.default_rng(5)
    adata.obs["donor"] = np.tile(["d1", "d2", "d3", "d4"], adata.n_obs // 4)
    adata.obs["condition"] = adata.obs["donor"].map({"d1": "ctrl", "d2": "ctrl", "d3": "stim", "d4": "stim"})
    shift = pd.DataFrame(rng.lognormal(0, 0.4, (4, adata.n_vars)), index=["d1", "d2", "d3", "d4"])
    adata.X = rng.poisson(np.asarray(adata.X) * shift.loc[adata.obs["donor"]].to_numpy()).astype("float32")
    return adata


def test_cells_as_replicates_give_false_hits_and_the_report_says_so(tmp_path, monkeypatch):
    adata = donors(simulate())
    _, result = run(tmp_path, adata, monkeypatch, "--contrast-groupby", "condition")
    row = result["data"]["contrasts"]["dataset"]["comparisons"][0]
    assert row["n_higher_in_group1"] + row["n_higher_in_group2"] > 20  # all false: there is no condition effect
    text = " ".join(result["data"]["warnings"])
    assert "independent replicate" in text and "ctrl: 2, stim: 2" in text and "--sample-col donor" in text


def test_one_donor_per_condition_is_called_out(tmp_path, monkeypatch):
    adata = simulate()
    adata.obs["donor"] = np.tile(["d1", "d2"], 120)
    adata.obs["condition"] = adata.obs["donor"].map({"d1": "ctrl", "d2": "stim"})
    _, result = run(tmp_path, adata, monkeypatch, "--contrast-groupby", "condition")
    assert "one sample cannot support" in " ".join(result["data"]["warnings"])


def test_pseudobulk_counts_are_the_sums_of_the_raw_counts(tmp_path, monkeypatch):
    adata = donors(simulate())
    out, _ = run(
        tmp_path, adata, monkeypatch, "--sample-col", "donor", "--min-cells", "0",
        "--contrast-groupby", "condition", "--contrast-scope", "within-cluster", "--contrast-clusterby", "truth",
    )  # fmt: skip
    table = pd.read_csv(out / "tables" / "pseudobulk_counts.csv", index_col="gene")
    metadata = pd.read_csv(out / "tables" / "pseudobulk_metadata.csv")
    expected = adata.to_df().groupby([adata.obs["donor"], adata.obs["truth"]]).sum()
    assert list(table.columns) == list(metadata["sample_id"]) and len(metadata) == 12
    for row in metadata.itertuples():
        np.testing.assert_array_equal(table[row.sample_id], expected.loc[(row.sample, row.cluster)][table.index])
        assert row.n_cells == 20


@settings(deadline=None, max_examples=25)
@given(st.lists(st.sampled_from(["a", "b", "c", None]), min_size=6, max_size=30), st.integers(0, 1000))
def test_pseudobulk_conserves_counts(samples, seed):
    if not any(samples):
        return
    counts = np.random.default_rng(seed).poisson(2, (len(samples), 7)).astype("float32")
    obs = pd.DataFrame({"s": pd.Series(samples, dtype="object").to_numpy()}, index=[f"c{i}" for i in range(len(samples))])
    table, metadata = so.pseudobulk(AnnData(counts, obs=obs), sample_col="s", groupby="", clusters=None)
    keep = np.array([sample is not None for sample in samples])
    np.testing.assert_array_equal(table.sum(axis=1), counts[keep].sum(axis=0))
    assert metadata["n_cells"].sum() == keep.sum()


def test_cluster_made_of_one_sample_is_flagged_as_possible_batch_effect(tmp_path, monkeypatch):
    """One cell type measured in two runs with a strong run effect. The two clusters are the runs."""
    adata = simulate(types=1, per_type=200)
    adata.obs["batch"] = ["run1"] * 100 + ["run2"] * 100
    X = np.asarray(adata.X)
    X[100:, 60:120] = np.random.default_rng(2).poisson(12, (100, 60))
    adata.X = X
    _, result = run(tmp_path, adata, monkeypatch, "--leiden-resolution", "0.3")
    assert result["summary"]["n_clusters"] == 2
    assert sum("may be a batch effect" in w for w in result["data"]["warnings"]) == 2


# --- what counts as raw counts -------------------------------------------------


def scaled(adata: AnnData, total: float) -> np.ndarray:
    X = np.asarray(adata.X, dtype=float)
    return X / X.sum(axis=1, keepdims=True) * total


@pytest.mark.parametrize("total", [1e4, 1e6])
@pytest.mark.parametrize("subset", [False, True])
def test_library_size_normalised_values_are_refused(total, subset):
    """CP10K and CPM without a log were clustered as counts. A gene subset no longer sums to a constant, so it is tested too."""
    adata = simulate()
    adata.X = scaled(adata, total)
    if subset:
        adata = adata[:, 20:150].copy()
    with pytest.raises(ValueError, match="normalised by library size"):
        so.check_raw_counts(adata)


def test_ambient_corrected_counts_pass_with_a_warning():
    adata = simulate()
    adata.X = np.asarray(adata.X) * np.random.default_rng(0).uniform(0.8, 1.0, adata.shape)
    assert "not whole numbers" in so.check_raw_counts(adata)[0]


@settings(deadline=None, max_examples=25)
@given(st.integers(0, 10_000), st.floats(0.1, 20))
def test_real_counts_are_never_refused(seed, rate):
    counts = np.random.default_rng(seed).poisson(rate, (30, 50)).astype("float32")
    counts[0, 0] = 1
    assert so.check_raw_counts(AnnData(counts)) == []


def test_missing_values_are_refused():
    adata = simulate()
    X = np.asarray(adata.X)
    X[0, 0] = np.nan
    adata.X = X
    with pytest.raises(ValueError, match="missing or infinite"):
        so.check_raw_counts(adata)


# --- genes -----------------------------------------------------------------------


def test_antibody_features_are_left_out(tmp_path, monkeypatch):
    """CITE-seq files hold antibody counts in the same matrix. They were normalised and clustered as genes."""
    adata = simulate()
    adata.var["feature_types"] = ["Antibody Capture"] * 5 + ["Gene Expression"] * (N_GENES - 5)
    _, result = run(tmp_path, adata, monkeypatch)
    assert result["summary"]["n_genes_before"] == N_GENES - 5
    assert any("5 features that are not genes" in w for w in result["data"]["warnings"])


def test_ensembl_index_uses_symbols_so_the_mitochondrial_filter_works(tmp_path, monkeypatch):
    """Twenty cells are half mitochondrial. With Ensembl IDs as the index, 0.1.0 found no MT genes and kept them all."""
    adata = simulate()
    X = np.asarray(adata.X)
    X[:20, -3:] = 400
    adata.X = X
    adata.var["feature_name"] = list(adata.var_names)
    adata.var_names = [f"ENSG{i:011d}" for i in range(N_GENES)]
    out, result = run(tmp_path, adata, monkeypatch)
    assert result["summary"]["n_cells_after"] == 220
    assert pd.read_csv(out / "tables" / "markers_top.csv")["names"].str.startswith("G").all()


def test_missing_mitochondrial_genes_are_reported():
    adata = simulate()[:, :100].copy()
    _, notes = so.prepare_genes(adata)
    assert "removed nothing" in notes[0]


# --- edge cases and errors ---------------------------------------------------------


def test_one_cluster_gives_no_markers_and_says_why(tmp_path, monkeypatch):
    out, result = run(tmp_path, simulate(types=1), monkeypatch, "--leiden-resolution", "0.01")
    assert result["summary"]["n_clusters"] == 1
    assert pd.read_csv(out / "tables" / "markers_top.csv").empty
    assert any("Only one cluster" in w for w in result["data"]["warnings"])


def test_single_cell_cluster_does_not_stop_the_run():
    adata = simulate(types=2, per_type=20)
    adata.obs["leiden"] = pd.Categorical(["0"] * 20 + ["1"] * 19 + ["2"])
    so._import_scanpy().pp.log1p(adata)
    _, _, top = so.run_markers(adata)
    assert set(top["cluster"]) == {"0", "1"}


def test_contrast_over_too_many_groups_is_refused_before_any_work(tmp_path, monkeypatch):
    adata = simulate()
    adata.obs["n"] = np.arange(240) // 2
    with pytest.raises(ValueError, match="120 groups"):
        run(tmp_path, adata, monkeypatch, "--contrast-groupby", "n")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    ("flags", "message"),
    [
        (("--sample-col", "nope"), "--sample-col not found"),
        (("--contrast-groupby", "nope"), "groupby column not found"),
        (("--min-genes", "9999"), "removed all cells"),
    ],
)
def test_errors_are_named_and_leave_no_output_folder(tmp_path, monkeypatch, flags, message):
    with pytest.raises(ValueError, match=message):
        run(tmp_path, simulate(), monkeypatch, *flags)
    assert not (tmp_path / "out").exists()


def test_used_output_folder_is_refused(tmp_path, monkeypatch):
    """Old contrast tables left in the folder would be read as results of the new run by diff-visualizer."""
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "old.csv").write_text("x")
    with pytest.raises(ValueError, match="not empty"):
        run(tmp_path, simulate(), monkeypatch)


def test_doublets_are_scored_per_sample(tmp_path, monkeypatch):
    """The Scrublet README says to run it on each sample separately."""
    pytest.importorskip("skimage")
    adata = donors(simulate())
    _, result = run(tmp_path, adata, monkeypatch, "--doublet-method", "scrublet", "--sample-col", "donor")
    assert result["data"]["doublet"]["per_sample"] == "donor"
    assert result["data"]["doublet"]["n_cells_scored"] == 240


def test_weak_cell_type_labels_are_shown_as_uncertain():
    clusters = pd.Series(["0"] * 10)
    labels = pd.Series(["B cell"] * 4 + ["T cell"] * 3 + ["NK"] * 3)
    table = so.aggregate_cluster_annotations(clusters, labels, pd.Series([0.9] * 10), "m.pkl")
    assert table.iloc[0]["support_fraction"] == 0.4  # 4 of 10 cells


def test_commands_sh_replays_the_run(tmp_path, monkeypatch):
    out, result = run(tmp_path, simulate(), monkeypatch, "--leiden-resolution", "0.5")
    env = {**os.environ, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
    done = subprocess.run(["bash", str(out / "reproducibility" / "commands.sh")], env=env, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr
    replay = json.loads((out / "replay" / "result.json").read_text())
    assert replay["summary"] == result["summary"]
    markers = "tables/markers_top.csv"
    assert (out / "replay" / markers).read_bytes() == (out / markers).read_bytes()
    listed = (out / "reproducibility" / "checksums.sha256").read_text()
    assert str(tmp_path) not in listed


def test_version_matches_skill_md():
    assert f"version: {so.SKILL_VERSION}" in (SKILL / "SKILL.md").read_text()
