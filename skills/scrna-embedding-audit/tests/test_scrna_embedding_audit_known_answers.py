"""Hand-calculated answers and input checks for scrna-embedding-audit.

The upstream fixture test shows agreement with scib-metrics. These tests use point sets small enough to work out on paper, from the definitions in
Rousseeuw 1987 (silhouette), Hubert and Arabie 1985 (adjusted Rand index) and Luecken et al. 2022 (scIB).

Tests marked xfail describe bugs found on 2026-12-23 that are not fixed yet. Remove the marker with the fix.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))

import embedding_audit_metrics as eam  # noqa: E402
import scrna_embedding_audit as sea  # noqa: E402

PAIRS = np.array([[0.0, 0], [1, 0], [10, 0], [11, 0]])


def test_silhouette_of_two_pairs_on_a_line():
    """Points 0, 1 and 10, 11. Outer points: a = 1, b = 10.5. Inner points: a = 1, b = 9.5. The result is rescaled as (s + 1) / 2."""
    outer, inner = 1 - 1 / 10.5, 1 - 1 / 9.5
    expected = ((outer + inner) / 2 + 1) / 2
    assert eam.silhouette_label(PAIRS, ["T", "T", "B", "B"]) == pytest.approx(expected)
    assert expected == pytest.approx(0.94987, abs=1e-5)


def test_silhouette_with_labels_across_the_pairs_is_below_half():
    """Labels T, B, T, B. For 0: a = 10, b = (1 + 11) / 2 = 6, s = -0.4. For 1: a = 10, b = (1 + 9) / 2 = 5, s = -0.5. The other two mirror them."""
    assert eam.silhouette_label(PAIRS, ["T", "B", "T", "B"]) == pytest.approx((-0.45 + 1) / 2)


def test_batches_in_separate_directions_score_zero_on_bras():
    """Cosine distance is 0 within each batch and 1 between them, so s = 1 and 1 - |s| = 0."""
    x = np.array([[1.0, 0], [2, 0], [0, 1], [0, 3]])
    assert eam.bras(x, ["T"] * 4, ["a", "a", "b", "b"]) == pytest.approx(0)


def test_batch_silhouette_punishes_every_distance_from_zero():
    """Both batches hold the points (1, 0) and (0, 1). a = sqrt(2), b = sqrt(2) / 2, s = -0.5, so the score is 0.5 although the batches are identical."""
    x = np.array([[1.0, 0], [0, 1], [1, 0], [0, 1]])
    assert eam.silhouette_batch(x, ["T"] * 4, ["a", "a", "b", "b"]) == pytest.approx(0.5)


def test_kmeans_scores_when_two_types_are_merged_and_one_is_split():
    """Three clear groups of 4. Labels: group 1 is A, group 2 is B, group 3 is half C and half A.

    Pairs in the same cluster 18, in the same label 6 + 15 + 1 = 22, in both 6 + 6 + 1 + 1 = 14, all 66.
    ARI = (14 - 18 * 22 / 66) / ((18 + 22) / 2 - 18 * 22 / 66) = 8 / 14.
    """
    x = np.repeat([[0.0, 0], [100, 0], [0, 100]], 4, axis=0) + np.tile([[0, 0], [0, 1], [1, 0], [1, 1]], (3, 1))
    labels = ["A"] * 4 + ["B"] * 4 + ["C"] * 2 + ["A"] * 2
    nmi, ari, _ = eam.kmeans_nmi_ari(x, labels)
    assert ari == pytest.approx(8 / 14)
    joint = {(0, "A"): 4, (1, "B"): 4, (2, "C"): 2, (2, "A"): 2}
    size = {"A": 6, "B": 4, "C": 2}
    mutual = sum(n / 12 * np.log(n * 12 / (4 * size[label])) for (_, label), n in joint.items())
    entropy = -sum(n / 12 * np.log(n / 12) for n in size.values())
    assert nmi == pytest.approx(mutual / ((np.log(3) + entropy) / 2))


def test_transfer_accuracy_is_the_mean_recall_per_label():
    """One nearest neighbour. Only the B cell at 20.2 lies next to a T cell of the other batch. T recall 6/6, B recall 3/4, mean 0.875 (plain accuracy is 0.9)."""
    x = np.array([[0, 10, 20, 50, 60, 0.1, 10.1, 20.1, 50.1, 20.2]]).T
    labels = ["T", "T", "T", "B", "B"] * 2
    assert eam.knn_transfer_accuracy(x, labels, ["a"] * 5 + ["b"] * 5, k=1)["accuracy"] == pytest.approx(0.875)


@pytest.mark.parametrize(
    ("diffs", "expected"),
    [
        ([0.03, 0.05, 0.07], "higher"),  # median 0.05, SD 0.02
        ([0.01, 0.05, 0.09], "not separable"),  # median 0.05, SD 0.04
        ([-0.03, -0.05, -0.07], "lower"),
        ([-0.01, 0.05, 0.06], "not separable"),
        ([5e-6, -5e-6, 0], "tied"),
        ([0.1, None, 0.1], "not evaluated"),
    ],
)
def test_verdict_rule_by_hand(diffs, expected):
    assert eam.verdict(diffs)["verdict"] == expected


@given(st.lists(st.floats(-1, 1), min_size=10, max_size=50))
def test_swapping_embedding_and_baseline_mirrors_the_verdict(diffs):
    swap = {"higher": "lower", "lower": "higher"}
    forward, backward = eam.verdict(diffs)["verdict"], eam.verdict([-d for d in diffs])["verdict"]
    assert backward == swap.get(forward, forward)


# --- whole runs ----------------------------------------------------------------------


@pytest.fixture
def cells(tmp_path):
    """240 cells, 3 types with 10 marker genes each, 2 donors. X_merged loses the difference between T and B and has no donor signal."""
    ad = pytest.importorskip("anndata")
    rng = np.random.default_rng(0)
    types, donors = np.repeat(["T", "B", "Doublet"], 80), np.tile(["d1", "d2"], 120)
    mean = np.full((240, 80), 2.0)
    for i, name in enumerate(["T", "B", "Doublet"]):
        mean[np.ix_(types == name, range(i * 10, i * 10 + 10))] = 10
    mean[np.ix_(donors == "d2", range(60, 80))] *= 4
    merged = rng.normal(size=(240, 5))
    merged[types == "Doublet", 0] += 12
    index = [f"c{i}" for i in range(240)]
    adata = ad.AnnData(rng.poisson(mean).astype("float32"), obs=pd.DataFrame({"cell_type": types, "donor": donors}, index=index))
    adata.obsm["X_merged"] = merged
    return adata


def run(adata, tmp_path, *flags) -> dict:
    adata.write_h5ad(tmp_path / "cells.h5ad")
    argv = ["--input", str(tmp_path / "cells.h5ad"), "--output", str(tmp_path / "out"), "--labels-key", "cell_type"]
    sea.main([*argv, "--n-resamples", "10", "--lisi-neighbors", "30", *flags])
    return json.loads((tmp_path / "out" / "result.json").read_text())


def test_embedding_that_mixes_donors_and_merges_types(cells, tmp_path):
    """X_merged holds no information about T versus B, by construction.

    The metrics that look at neighbours show the loss. The silhouette does not: it is higher than for the 50-component baseline, because distances in 5
    dimensions contain less noise. SKILL.md warns about reading the silhouette alone, and this test keeps that warning true.
    """
    verdicts = run(cells, tmp_path, "--batch-key", "donor")["verdicts"]["X_merged"]["per_metric"]
    assert verdicts["ilisi"]["verdict"] == "higher"
    assert {verdicts[m]["verdict"] for m in ("clisi", "knn_transfer_accuracy")} == {"lower"}
    assert verdicts["ari_kmeans"]["full_value"] < 0.6 < verdicts["ari_kmeans"]["baseline_value"]
    assert verdicts["silhouette_label"]["verdict"] == "higher"


def test_isolated_labels_repeats_the_silhouette_when_every_label_is_in_every_batch():
    """With equal type sizes and no isolated type, both metrics are the same number. "Higher on 2 metrics" is then one finding."""
    x, labels, batches = np.random.default_rng(1).normal(size=(40, 3)), ["T", "T", "B", "B"] * 10, ["a", "b"] * 20
    assert eam.isolated_labels(x, labels, batches) == pytest.approx(eam.silhouette_label(x, labels))


def test_excluded_label_is_dropped_and_counted(cells, tmp_path):
    result = run(cells, tmp_path, "--exclude-labels", "Doublet")
    assert (result["cells_scored"], result["cells_dropped"]) == (160, {"excluded_label": 80})


@pytest.mark.xfail(reason="a value in --exclude-labels that matches no cell is ignored without a warning")
def test_misspelt_excluded_label_is_reported(cells, tmp_path):
    result = run(cells, tmp_path, "--exclude-labels", "doublet")
    assert any("doublet" in warning for warning in result["warnings"])


@pytest.mark.xfail(reason="IndexError from scanpy when a batch is too small for batch-aware gene selection", raises=IndexError)
def test_batch_of_one_cell_gives_a_clear_error_or_a_result(cells, tmp_path):
    cells.obs["donor"] = ["solo", *cells.obs["donor"][1:]]
    try:
        run(cells, tmp_path, "--batch-key", "donor", "--n-top-hvg", "40")
    except SystemExit as stop:
        assert stop.code == 2


@pytest.mark.xfail(reason="a batch column with one value per cell is scored without a warning")
def test_one_batch_per_cell_is_reported(cells, tmp_path):
    cells.obs["donor"] = list(cells.obs_names)
    assert any("batch" in warning.lower() for warning in run(cells, tmp_path, "--batch-key", "donor")["warnings"])


@pytest.mark.xfail(reason="the text 'nan' and empty text count as cell types")
def test_text_for_missing_labels_is_reported(cells, tmp_path):
    cells.obs["cell_type"] = ["nan" if i % 5 == 0 else name for i, name in enumerate(cells.obs["cell_type"])]
    result = run(cells, tmp_path)
    assert "nan" not in result["labels"]["counts"] or any("nan" in warning for warning in result["warnings"])


@pytest.mark.xfail(reason="the report holds the full path of the input file, which can contain a user or patient name")
def test_report_does_not_hold_the_full_input_path(cells, tmp_path):
    run(cells, tmp_path)
    assert str(tmp_path) not in (tmp_path / "out" / "report.md").read_text()


@pytest.mark.xfail(reason="CP10K values rounded to whole numbers pass as counts")
def test_rounded_cp10k_is_refused_or_reported(cells, tmp_path):
    cells.X = np.rint(cells.X / cells.X.sum(axis=1, keepdims=True) * 1e4)
    assert any("normalised" in warning for warning in run(cells, tmp_path)["warnings"])
