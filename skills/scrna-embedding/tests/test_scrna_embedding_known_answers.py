"""Known-answer, property and error-path tests for scrna-embedding.

scvi-tools is a large optional install. Most tests swap the trained model for PCA, so the checks, metrics, files and hand-off are
tested everywhere. The last tests train a real scVI model on data with a planted batch effect, and are skipped without scvi-tools.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

pytest.importorskip("scanpy")
from anndata import AnnData, read_h5ad  # noqa: E402
from scipy import sparse  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))
sys.path.insert(0, str(SKILL.parent / "scrna-orchestrator"))

import scrna_embedding as se  # noqa: E402

N_GENES = 200


def simulate(per_group: int = 60, seed: int = 0) -> AnnData:
    """Three types in two batches. Genes G0-G29 mark the types, G100-G139 are raised in batch b2 only."""
    rng = np.random.default_rng(seed)
    base = rng.gamma(2, 1.0, N_GENES)
    blocks, obs = [], []
    for batch in ("b1", "b2"):
        for kind in range(3):
            rate = base.copy()
            rate[kind * 10 : kind * 10 + 10] += 12
            if batch == "b2":
                rate[100:140] += 8
            blocks.append(rng.poisson(rate, (per_group, N_GENES)))
            obs += [(batch, f"T{kind}")] * per_group
    genes = [f"G{i}" for i in range(N_GENES - 2)] + ["MT-1", "MT-2"]
    frame = pd.DataFrame(obs, columns=["batch", "cell_type"], index=[f"c{i}" for i in range(len(obs))])
    return AnnData(np.vstack(blocks).astype("float32"), obs=frame, var=pd.DataFrame(index=genes))


@pytest.fixture
def pca_model(monkeypatch):
    """Stand in for the trained model with PCA of the log counts."""

    def fake(adata_model, **_):
        logged = np.log1p(np.asarray(adata_model.X))
        u, d, _ = np.linalg.svd(logged - logged.mean(axis=0), full_matrices=False)
        return SimpleNamespace(get_latent_representation=lambda: u[:, :10] * d[:10]), "cpu"

    monkeypatch.setattr(se, "train_embedding_model", fake)


def run(folder: Path, adata: AnnData, monkeypatch, *flags: str):
    adata.write_h5ad(folder / "in.h5ad")
    argv = ["x", "--input", str(folder / "in.h5ad"), "--output", str(folder / "out"), "--min-genes", "10", *flags]
    monkeypatch.setattr(sys, "argv", argv)
    se.run_pipeline(se.parse_args())
    return folder / "out", json.loads((folder / "out" / "result.json").read_text())


# --- mixing metrics: arithmetic on hand-built graphs -------------------------------


def graph(batches: list[str], edges: np.ndarray) -> AnnData:
    adata = AnnData(np.zeros((len(batches), 1)), obs=pd.DataFrame({"b": batches}, index=[str(i) for i in range(len(batches))]))
    adata.obsp["connectivities"] = sparse.csr_matrix(edges)
    adata.obsm["X_scvi"] = np.random.default_rng(0).normal(size=(len(batches), 2))
    return adata


def metrics(adata: AnnData) -> dict:
    table = se.compute_batch_mixing_metrics(adata, batch_key="b")
    return dict(zip(table["metric"], table["value"]))


def test_unequal_batches_have_a_low_ceiling():
    """90 and 10 cells, everyone a neighbour of everyone. By hand: chance level 1 - (0.9^2 + 0.1^2) = 0.18, observed
    (90 x 10/99 + 10 x 90/99) / 100 = 0.1818. Full mixing, though 0.18 looks poor next to "higher is better"."""
    found = metrics(graph(["a"] * 90 + ["b"] * 10, np.ones((100, 100)) - np.eye(100)))
    assert found["expected_cross_batch_neighbor_fraction"] == 0.18
    assert found["mean_cross_batch_neighbor_fraction"] == 0.1818
    assert found["mixing_relative_to_expected"] == pytest.approx(1.01, abs=0.001)


def test_batches_with_no_shared_edges_have_zero_mixing():
    block = np.ones((10, 10)) - np.eye(10)
    found = metrics(graph(["a"] * 10 + ["b"] * 10, np.block([[block, np.zeros((10, 10))], [np.zeros((10, 10)), block]])))
    assert found["mean_cross_batch_neighbor_fraction"] == found["mixing_relative_to_expected"] == found["mean_neighbor_batch_entropy"] == 0


@settings(deadline=None, max_examples=30)
@given(st.integers(2, 25), st.integers(2, 25), st.integers(2, 25))
def test_chance_level_is_the_gini_simpson_index(a, b, c):
    n = a + b + c
    found = metrics(graph(["a"] * a + ["b"] * b + ["c"] * c, np.ones((n, n)) - np.eye(n)))
    assert found["expected_cross_batch_neighbor_fraction"] == pytest.approx(1 - (a * a + b * b + c * c) / n**2, abs=1e-4)
    assert 0 < found["mean_neighbor_batch_entropy"] <= 1


# --- batches and labels ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("values", "message"),
    [
        (["b1"] * 360, "one value only"),
        ([None] * 5 + ["b1"] * 175 + ["b2"] * 180, "5 cells have no value"),
        ([f"c{i}" for i in range(360)], "looks like a cell name"),
    ],
)
def test_unusable_batch_columns_are_refused(tmp_path, monkeypatch, values, message):
    """Version 0.1.0 trained on all three. Missing values became a batch called "nan"."""
    adata = simulate()
    adata.obs["batch"] = values
    with pytest.raises(ValueError, match=message):
        run(tmp_path, adata, monkeypatch, "--batch-key", "batch")
    assert not (tmp_path / "out").exists()


def test_batch_that_equals_the_condition_is_called_out():
    adata = simulate()
    adata.obs["condition"] = adata.obs["batch"].map({"b1": "control", "b2": "treated"})
    assert "`condition` split the cells in exactly the same way" in " ".join(se.check_batches(adata, "batch"))
    adata.obs["condition"] = np.tile(["control", "treated"], 180)
    assert se.check_batches(adata, "batch") == []


def test_variable_genes_are_ranked_within_batches():
    """2,000 genes, 30 of them type markers and 40 raised in one batch. Ranked over the pooled cells, the batch genes crowd out half of the
    markers among the top 100. Ranked within batches, nearly all markers come back."""
    rng = np.random.default_rng(0)
    base = rng.gamma(2, 1.0, 2000)
    blocks, batches = [], []
    for batch in ("b1", "b2"):
        for kind in range(3):
            rate = base.copy()
            rate[kind * 10 : kind * 10 + 10] += 12
            rate[100:140] += 12 * (batch == "b2")
            blocks.append(rng.poisson(rate, (60, 2000)))
            batches += [batch] * 60
    obs = pd.DataFrame({"batch": batches}, index=[f"c{i}" for i in range(360)])
    adata = AnnData(np.vstack(blocks).astype("float32"), obs=obs, var=pd.DataFrame(index=[f"G{i}" for i in range(2000)]))
    found = {}
    for key in ("batch", ""):
        _, model, _ = se.prepare_training_data(adata, 100, key)
        found[key] = len(set(model.var_names) & {f"G{i}" for i in range(30)})
    assert found["batch"] >= 25 > found[""]


def labels(values: list[str], unlabeled: str):
    adata = AnnData(np.ones((len(values), 2)), obs=pd.DataFrame({"t": values}, index=[str(i) for i in range(len(values))]))
    return se.prepare_label_obs(adata, method="scanvi", labels_key="t", unlabeled_category=unlabeled)[1]


def test_misspelt_unlabelled_value_is_refused():
    """With `Unknown` given and `unknown` in the data, the unlabelled cells were learned as a cell type of their own."""
    with pytest.raises(ValueError, match="`unknown` looks like the unlabelled value"):
        labels(["T"] * 20 + ["B"] * 20 + ["unknown"] * 20, "Unknown")


def test_labels_need_two_known_types_and_rare_ones_are_named():
    with pytest.raises(ValueError, match="at least 2 known labels"):
        labels(["T"] * 20 + ["Unknown"] * 20, "Unknown")
    info = labels(["T"] * 20 + ["B"] * 20 + ["pDC"] * 3 + ["Unknown"] * 5, "Unknown")
    assert info["n_unlabeled_cells"] == 5
    assert "pDC" in info["warnings"][0]


# --- training length ---------------------------------------------------------------------


@pytest.mark.parametrize(("cells", "epochs"), [(500, 400), (20_000, 400), (40_000, 200), (100_000, 80), (100_000_000, 1)])
def test_recommended_epochs(cells, epochs):
    """scvi-tools: min(round(20000 / n_cells x 400), 400), at least 1 (docs: scvi.model.get_max_epochs_heuristic)."""
    assert se.recommended_epochs(cells) == epochs


# --- the whole run, with PCA in place of the model ------------------------------------------


def test_integrated_file_holds_raw_counts_and_log_values(tmp_path, monkeypatch, pca_model):
    adata = simulate()
    out, result = run(tmp_path, adata, monkeypatch, "--batch-key", "batch", "--min-cells", "0")
    saved = read_h5ad(out / "integrated.h5ad")
    raw = np.asarray(adata.X, dtype=float)
    np.testing.assert_array_equal(np.asarray(saved.layers["counts"]), raw)
    np.testing.assert_allclose(np.asarray(saved.X), np.log1p(raw / raw.sum(axis=1, keepdims=True) * 1e4), rtol=1e-4)
    assert saved.obsm["X_scvi"].shape == (360, 10)
    assert list(saved.obs_names) == list(adata.obs_names)
    assert result["summary"]["batch_mixing"]["expected_cross_batch_neighbor_fraction"] == 0.5
    assert result["summary"]["max_epochs"] == 400  # 0.1.0 used 20
    assert any("still largely apart" in w for w in result["data"]["warnings"])  # PCA does not integrate


def test_orchestrator_reads_the_integrated_file(tmp_path, monkeypatch, pca_model):
    import scrna_orchestrator as so

    adata = simulate()
    out, _ = run(tmp_path, adata, monkeypatch, "--batch-key", "batch", "--min-cells", "0")
    loaded, *_, context = so.load_data(str(out / "integrated.h5ad"), False, 0)
    assert context["resolved_use_rep"] == "X_scvi"
    np.testing.assert_array_equal(np.asarray(loaded.X), np.asarray(adata.X))


@pytest.mark.parametrize("total", [1e4, 1e6])
def test_library_size_normalised_values_are_refused(tmp_path, monkeypatch, total):
    """scVI models counts. CP10K or CPM values without a log passed the shared check."""
    adata = simulate()
    X = np.asarray(adata.X, dtype=float)
    adata.X = X / X.sum(axis=1, keepdims=True) * total
    with pytest.raises(ValueError, match="normalised by library size"):
        run(tmp_path, adata, monkeypatch)
    assert not (tmp_path / "out").exists()


def test_replay_goes_to_a_new_folder_and_values_are_quoted(tmp_path, monkeypatch, pca_model):
    """The old script replayed into the used folder, which the skill refuses, and did not quote column names."""
    adata = simulate()
    adata.obs["my batch"] = adata.obs["batch"]
    out, _ = run(tmp_path, adata, monkeypatch, "--batch-key", "my batch")
    text = (out / "reproducibility" / "commands.sh").read_text()
    assert "'my batch'" in text
    assert "/replay" in text


def test_short_training_is_called_out(tmp_path, monkeypatch, pca_model):
    _, result = run(tmp_path, simulate(), monkeypatch, "--max-epochs", "20")
    assert any("trained for 20 epochs" in w and "400" in w for w in result["data"]["warnings"])


def test_missing_scvi_is_named_and_leaves_no_output(tmp_path, monkeypatch):
    def missing():
        raise RuntimeError("scvi-tools is required for scrna-embedding.")

    monkeypatch.setattr(se, "_import_scvi", missing)
    with pytest.raises(RuntimeError, match="scvi-tools is required"):
        run(tmp_path, simulate(), monkeypatch)
    assert not (tmp_path / "out").exists()


def test_bad_options_are_named():
    base = dict(method="scvi", labels_key=None, unlabeled_category=None, latent_dim=10, max_epochs=20, n_neighbors=15)
    for change, message in (({"latent_dim": 1}, "latent-dim"), ({"max_epochs": 0}, "max-epochs"), ({"n_neighbors": 1}, "n-neighbors")):
        with pytest.raises(ValueError, match=message):
            se.validate_args(argparse.Namespace(**{**base, **change}))


def test_version_matches_skill_md():
    assert f"version: {se.SKILL_VERSION}" in (SKILL / "SKILL.md").read_text()


# --- real scVI -----------------------------------------------------------------------------------


@pytest.mark.slow
def test_scvi_mixes_batches_and_keeps_cell_types_apart(tmp_path, monkeypatch):
    """Planted answer: both batches hold the same three types, so batches should mix and each cell's neighbours should share its type.
    With the old default of 20 epochs, mixing on such data was 0."""
    pytest.importorskip("scvi")
    from sklearn.neighbors import NearestNeighbors

    out, result = run(tmp_path, simulate(per_group=100), monkeypatch, "--batch-key", "batch", "--accelerator", "cpu")
    assert result["summary"]["batch_mixing"]["mixing_relative_to_expected"] > 0.7
    saved = read_h5ad(out / "integrated.h5ad")
    latent, kinds = saved.obsm["X_scvi"], saved.obs["cell_type"].to_numpy()
    neighbours = NearestNeighbors(n_neighbors=11).fit(latent).kneighbors(latent, return_distance=False)[:, 1:]
    assert (kinds[neighbours] == kinds[:, None]).mean() > 0.9
