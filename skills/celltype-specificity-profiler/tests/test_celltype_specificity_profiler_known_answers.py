"""Known-answer, property and error-path tests for celltype-specificity-profiler. No test needs the network.

The bugs found on 2026-12-23 are fixed; the tests that described them are plain tests now, so a regression fails instead of passing as expected.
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

import profiler  # noqa: E402

ad = pytest.importorskip("anndata")
KEYS = ["A"] * 30 + ["B"] * 30 + ["C"] * 30


def write_atlas(folder: Path, values, types=KEYS, *, genes=("GENE",), obs=None, var=None) -> Path:
    X = np.asarray(values, dtype="float32").reshape(len(types), -1)
    table = pd.DataFrame({"cell_type": types, **(obs or {})}, index=[f"c{i}" for i in range(len(types))])
    adata = ad.AnnData(X, obs=table, var=pd.DataFrame(var or {}, index=list(genes)))
    adata.write_h5ad(folder / "atlas.h5ad")
    return folder / "atlas.h5ad"


def run(folder: Path, values, types=KEYS, *flags, genes=("GENE",), gene="GENE", obs=None, var=None) -> dict:
    atlas = write_atlas(folder, values, types, genes=genes, obs=obs, var=var)
    # --overwrite, because several tests below run twice into the same folder; the guard
    # itself is tested in test_a_used_output_folder_is_refused.
    profiler.main(["--atlas", str(atlas), "--gene", gene, "--output", str(folder / "out"), "--overwrite", *flags])
    return json.loads((folder / "out" / "profile.json").read_text())


# --- tau: arithmetic from the published formula, sum(1 - x/max) / (n - 1) -----------


@pytest.mark.parametrize(
    ("means", "expected"),
    [
        ([0, 8, 0, 0, 0, 2, 0, 2, 0, 0, 0, 0], 10.5 / 11),  # nine terms of 1, two of 0.75
        ([4, 2, 2, 2, 2], 2 / 4),
        ([10, 9, 8], 0.3 / 2),
        ([1, 0], 1),
    ],
)
def test_tau_by_hand(means, expected):
    assert profiler.compute_tau(means) == pytest.approx(expected)


positive = st.lists(st.floats(0.01, 100), min_size=2, max_size=20)


@given(positive, st.floats(0.01, 100), st.randoms())
def test_tau_ignores_scale_and_order(means, factor, rnd):
    tau = profiler.compute_tau(means)
    shuffled = means[:]
    rnd.shuffle(shuffled)
    assert 0 <= tau <= 1
    assert profiler.compute_tau([m * factor for m in shuffled]) == pytest.approx(tau, abs=1e-9)


@given(positive)
def test_silent_cell_types_raise_tau(means):
    """Adding a cell type without expression can only make a gene look more specific. Tau therefore depends on the atlas."""
    assert profiler.compute_tau([*means, 0.0]) >= profiler.compute_tau(means) - 1e-12


# --- bimodality coefficient: Pfister et al. 2013, Frontiers in Psychology 4:700, Table A1 ------

TABLE_A1 = {
    "A": ([3, 5, 5, 10, 17, 20, 17, 10, 5, 5, 3], 0.34),
    "B": ([2, 26, 14, 6, 2, 0, 2, 6, 14, 26, 2], 0.79),
    "C": ([2, 3, 3, 3, 3, 4, 5, 11, 21, 41, 4], 0.73),
    "D": ([2, 3, 6, 17, 3, 4, 5, 12, 14, 30, 4], 0.67),
}


@pytest.mark.parametrize("name", TABLE_A1)
def test_bimodality_matches_the_published_table(name):
    """C has one peak and a long tail, yet scores above D, which has two peaks. A high value alone does not show two groups."""
    frequencies, expected = TABLE_A1[name]
    values = np.repeat(np.arange(1, 12), frequencies)
    assert len(values) == 100
    assert round(profiler.bimodality_coefficient(values), 2) == expected


def test_bimodality_of_a_uniform_distribution_is_five_ninths():
    assert profiler.bimodality_coefficient(np.linspace(0, 1, 20001)) == pytest.approx(5 / 9, abs=1e-3)


@given(st.lists(st.integers(0, 50), min_size=5, max_size=40).filter(lambda v: len(set(v)) > 1), st.integers(1, 9), st.integers(-20, 20))
def test_bimodality_ignores_shift_and_scale(values, scale, shift):
    moved = [v * scale + shift for v in values]
    assert profiler.bimodality_coefficient(moved) == pytest.approx(profiler.bimodality_coefficient(values), rel=1e-6)


# --- whole runs ---------------------------------------------------------------------


def test_means_fractions_and_tau_of_a_small_atlas(tmp_path):
    """A: 15 of 30 cells at 4, mean 2. B: all at 1. C: none. tau = (0 + 0.5 + 1) / 2 = 0.75."""
    result = run(tmp_path, [4] * 15 + [0] * 15 + [1] * 30 + [0] * 30)
    assert result["tau"] == 0.75
    assert result["interpretation"].startswith("cell-type-specific")
    stats = {row["cell_type"]: row for row in result["per_celltype_stats"]}
    assert (stats["A"]["mean_expr"], stats["A"]["pct_expressing"], stats["A"]["median_expr"]) == (2.0, 0.5, 2.0)
    assert (stats["C"]["mean_expr"], stats["C"]["n_cells"]) == (0.0, 30)
    table = pd.read_csv(tmp_path / "out" / "per_celltype.csv")
    assert list(table["cell_type"]) == ["A", "B", "C"]


def test_types_below_20_cells_are_left_out_of_tau(tmp_path):
    """19 cells are left out and 20 are kept. Without D, tau of [2, 2, 2] is 0."""
    result = run(tmp_path, [2] * 90 + [0] * 19, KEYS + ["D"] * 19)
    assert (result["tau"], result["n_cell_types_excluded_small"]) == (0.0, 1)
    result = run(tmp_path, [2] * 90 + [0] * 20, KEYS + ["D"] * 20)
    assert result["tau"] == pytest.approx(1 / 3, abs=1e-4)


def test_tissue_restricts_the_cells(tmp_path):
    obs = {"tissue": ["lung", "liver"] * 45}
    result = run(tmp_path, [2, 0] * 45, KEYS, "--tissue", "lung", obs=obs)
    assert {row["n_cells"] for row in result["per_celltype_stats"]} == {15}
    assert result["per_celltype_stats"][0]["pct_expressing"] == 1.0


def test_bundled_example_is_consistent_with_itself():
    """Tau in the stored PBMC result, recomputed from its own table of means (rounded to 4 decimals)."""
    stored = json.loads((SKILL / "examples" / "expected_demo_profile.json").read_text())
    means = np.array([row["mean_expr"] for row in stored["per_celltype_stats"] if row["n_cells"] >= 20])
    assert stored["tau"] == pytest.approx(np.sum(1 - means / means.max()) / (len(means) - 1), abs=2e-4)


@pytest.mark.parametrize(
    ("gene", "flags", "message"),
    [("NOPE", (), "not found in atlas"), ("GENE", ("--tissue", "lung"), "no 'tissue' column")],
)
def test_missing_gene_or_tissue_stops_the_run(tmp_path, gene, flags, message):
    with pytest.raises(SystemExit, match=message):
        run(tmp_path, [1] * 90, KEYS, *flags, gene=gene)
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(("argv", "message"), [([], "--atlas is required"), (["--atlas", "x.h5ad"], "--gene is required")])
def test_missing_arguments_are_named(argv, message):
    with pytest.raises(SystemExit, match=message):
        profiler.main(argv)


# --- bugs found on 2026-12-23, now fixed ------------------------------------------


def test_silent_gene_is_not_called_broadly_expressed(tmp_path):
    assert run(tmp_path, [0] * 90)["interpretation"] != "broadly expressed"


def test_one_cell_type_gives_no_interpretation(tmp_path):
    result = run(tmp_path, [1, 2] * 15, ["A"] * 30)
    assert result["tau"] is None and result["interpretation"] != "broadly expressed"


def test_one_expressing_cell_is_not_called_specific(tmp_path):
    result = run(tmp_path, [3] + [0] * 8999, ["A"] * 3000 + ["B"] * 3000 + ["C"] * 3000)
    assert not result["interpretation"].startswith("cell-type-specific")


def test_scaled_matrix_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path, np.random.default_rng(0).normal(size=90))


def test_top_cell_type_has_enough_cells(tmp_path):
    result = run(tmp_path, [0.1] * 60 + [9] * 3, ["A"] * 30 + ["B"] * 30 + ["tiny"] * 3)
    assert result["top_cell_types"][0]["cell_type"] != "tiny"


def test_tau_does_not_depend_on_rounding(tmp_path):
    """Means 0.00004, 0 and 0: tau is 1, whatever the unit."""
    assert run(tmp_path, [0.00004] * 30 + [0] * 60)["tau"] == 1.0


def test_unknown_cell_type_column_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path, [1] * 90, KEYS, "--cell-type-key", "cell_typ")


def test_cells_without_a_label_do_not_crash(tmp_path):
    run(tmp_path, [1] * 90, ["A"] * 30 + ["B"] * 30 + [None] * 30)


def test_repeated_gene_name_gives_a_clear_error(tmp_path):
    """Two columns named GENE used to give `IndexError: boolean index did not match indexed array`, from 180 values for 90 cells."""
    with pytest.raises(SystemExit, match="occurs 2 times"):
        run(tmp_path, np.ones((90, 2)), genes=("GENE", "GENE"))


def test_symbol_column_is_searched_when_the_index_holds_ensembl_ids(tmp_path):
    assert run(tmp_path, [1] * 90, genes=("ENSG00000156738",), gene="MS4A1", var={"feature_name": ["MS4A1"]})["gene"] == "MS4A1"


def test_trial_prior_is_not_attached_to_a_broad_gene(tmp_path):
    result = run(tmp_path, [2] * 90, KEYS, "--trial-prior")
    assert result["tau"] == 0
    assert "phase_I_to_II_OR" not in result["trial_prior"]


def test_counts_in_x_are_reported(tmp_path):
    """Whole numbers up to 40 are not log1p(CP10K), whose ceiling is log1p(10,000) = 9.2. Tau on counts follows sequencing depth."""
    result = run(tmp_path, [40] * 30 + [3] * 30 + [0] * 30)
    assert any("looks like counts" in note for note in result["input_notes"])


def test_a_used_output_folder_is_refused(tmp_path):
    """Other ClawBio skills refuse a non-empty --output unless --overwrite is given; this one overwrote the files."""
    atlas = write_atlas(tmp_path, [1] * 90)
    argv = ["--atlas", str(atlas), "--gene", "GENE", "--output", str(tmp_path / "out")]
    profiler.main(argv)
    with pytest.raises(SystemExit, match="not empty"):
        profiler.main(argv)
    assert profiler.main([*argv, "--overwrite"]) == 0
