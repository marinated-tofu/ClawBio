"""Tests for clawbio.common.scrna_io input screening."""

from __future__ import annotations

import numpy as np
import pytest

from clawbio.common import scrna_io

ad = pytest.importorskip("anndata")


def _adata(matrix):
    return ad.AnnData(np.asarray(matrix, dtype="float32"))


def test_cp10k_rounded_to_whole_numbers_is_named_as_normalised():
    """Every cell sums to 10,000 after `round(x / total * 1e4)`, so the integer check alone lets it through."""
    counts = np.random.default_rng(0).poisson(3.0, size=(40, 200)).astype(float)
    cp10k = np.rint(counts / counts.sum(axis=1, keepdims=True) * 1e4)
    reason = scrna_io.detect_fixed_total_normalisation(_adata(cp10k))
    assert reason is not None
    assert "CP10K" in reason and "10,000" in reason


def test_cpm_is_named_as_normalised():
    counts = np.random.default_rng(1).poisson(3.0, size=(40, 200)).astype(float)
    cpm = counts / counts.sum(axis=1, keepdims=True) * 1e6
    reason = scrna_io.detect_fixed_total_normalisation(_adata(cpm))
    assert reason is not None and "CPM" in reason


def test_raw_counts_are_not_called_normalised():
    """Real library sizes differ widely between cells, so the per-cell totals are not constant."""
    rng = np.random.default_rng(2)
    depth = rng.integers(500, 20_000, size=40)
    counts = np.vstack([rng.multinomial(d, np.full(200, 1 / 200)) for d in depth]).astype(float)
    assert scrna_io.detect_fixed_total_normalisation(_adata(counts)) is None
    assert (
        scrna_io.detect_processed_input_reason(_adata(counts), expected_input="raw counts") is None
    )


def test_a_normalised_matrix_is_refused_by_the_loader(tmp_path):
    counts = np.random.default_rng(3).poisson(3.0, size=(40, 200)).astype(float)
    adata = _adata(np.rint(counts / counts.sum(axis=1, keepdims=True) * 1e4))
    path = tmp_path / "cp10k.h5ad"
    adata.write_h5ad(path)
    with pytest.raises(ValueError, match="CP10K"):
        scrna_io.load_count_adata(
            path, h5ad_loader=ad.read_h5ad, expected_input="raw UMI counts"
        )


def test_fewer_than_five_cells_is_not_judged():
    assert scrna_io.detect_fixed_total_normalisation(_adata(np.ones((3, 10)))) is None
