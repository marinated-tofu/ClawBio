"""Tests for the celltype-specificity-profiler skill."""
import json
import os
import subprocess
import sys

import numpy as np
import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)

from profiler import bimodality_coefficient, compute_tau  # noqa: E402


# --------------------------- compute_tau ---------------------------------- #
def test_tau_uniform_is_zero():
    assert compute_tau([3.0, 3.0, 3.0, 3.0]) == pytest.approx(0.0)


def test_tau_single_celltype_is_one():
    # one cell type expresses, the rest are off -> tau == 1
    assert compute_tau([5.0, 0.0, 0.0, 0.0]) == pytest.approx(1.0)


def test_tau_in_unit_interval_for_random_inputs():
    rng = np.random.default_rng(0)
    for _ in range(50):
        means = rng.uniform(0, 10, size=rng.integers(2, 12))
        tau = compute_tau(means)
        assert 0.0 <= tau <= 1.0


def test_tau_intermediate_value():
    # x = [2, 1]; tau = (1 - 2/2) + (1 - 1/2) / (n-1=1) = 0.5
    assert compute_tau([2.0, 1.0]) == pytest.approx(0.5)


def test_tau_needs_two_celltypes():
    assert np.isnan(compute_tau([4.0]))


# --------------------- bimodality_coefficient ----------------------------- #
def test_bc_bimodal_high():
    # two well-separated clusters -> strongly bimodal -> BC near/above ~0.8
    vals = [0.0] * 50 + [10.0] * 50
    assert bimodality_coefficient(vals) > 0.8


def test_bc_unimodal_low():
    rng = np.random.default_rng(1)
    vals = rng.normal(0, 1, size=2000)
    # a normal distribution has BC well below the 5/9 bimodality benchmark
    assert bimodality_coefficient(vals) < 0.555


def test_bc_needs_four_values():
    assert np.isnan(bimodality_coefficient([1.0, 2.0, 3.0]))


def test_bc_constant_is_nan():
    assert np.isnan(bimodality_coefficient([2.0, 2.0, 2.0, 2.0, 2.0]))


# --------------------------- end-to-end ----------------------------------- #
# --demo runs on the real, scanpy-bundled pbmc3k dataset (no synthetic fixture).
# Default demo gene is MS4A1, a canonical B-cell marker -> highly cell-type-specific.
def test_end_to_end_demo(tmp_path):
    out = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            os.path.join(SKILL_DIR, "profiler.py"),
            "--demo",
            "--trial-prior",
            "--out",
            str(out),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    # stdout is valid JSON
    stdout_profile = json.loads(result.stdout)
    assert stdout_profile["skill"] == "celltype-specificity-profiler"

    profile_path = out / "profile.json"
    assert profile_path.exists()
    profile = json.loads(profile_path.read_text())

    expected_keys = {
        "skill",
        "gene",
        "atlas",
        "tau",
        "tau_threshold",
        "n_cell_types_used_for_tau",
        "n_cell_types_excluded_small",
        "bimodality_coefficient",
        "interpretation",
        "low_expression",
        "top_cell_types",
        "per_celltype_stats",
        "trial_prior",
    }
    assert expected_keys <= set(profile.keys())

    assert profile["gene"] == "MS4A1"
    assert 0.0 <= profile["tau"] <= 1.0
    assert profile["low_expression"] is False
    assert profile["top_cell_types"][0]["cell_type"] == "B cells"
    assert profile["trial_prior"]["phase_I_to_II_OR"] == 1.27
    # pbmc3k has 8 louvain clusters; Megakaryocytes (~15 cells) is dropped from
    # tau under the Zhang et al. 2026 <20-cell exclusion.
    assert profile["n_cell_types_excluded_small"] == 1
    assert profile["n_cell_types_used_for_tau"] == 7

    # side-car files
    assert (out / "per_celltype.csv").exists()
    repro = out / "reproducibility"
    assert (repro / "commands.sh").exists()
    assert (repro / "environment.yml").exists()
    assert (repro / "checksums.sha256").exists()


def test_demo_tau_in_expected_range(tmp_path):
    out = tmp_path / "out2"
    subprocess.run(
        [
            sys.executable,
            os.path.join(SKILL_DIR, "profiler.py"),
            "--demo",
            "--out",
            str(out),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    profile = json.loads((out / "profile.json").read_text())
    # MS4A1 is B-cell restricted in pbmc3k -> very high tau.
    assert profile["tau"] >= 0.85
    assert profile["interpretation"] == "cell-type-specific (tau > 0.69)"


def test_demo_reproducibility_bundle(tmp_path):
    import hashlib

    out = tmp_path / "out3"
    subprocess.run(
        [sys.executable, os.path.join(SKILL_DIR, "profiler.py"), "--demo", "--output", str(out)],
        check=True,
        capture_output=True,
        text=True,
    )
    repro = out / "reproducibility"
    for name in ("commands.sh", "environment.yml", "checksums.sha256"):
        assert (repro / name).exists(), name

    commands = (repro / "commands.sh").read_text()
    assert "python skills/celltype-specificity-profiler/profiler.py" in commands
    assert "--demo" in commands
    assert SKILL_DIR not in commands

    env = (repro / "environment.yml").read_text()
    for dep in ("scanpy", "anndata", "numpy", "scipy", "pandas"):
        assert dep in env

    labels = set()
    for line in (repro / "checksums.sha256").read_text().splitlines():
        digest, label = line.split("  ", 1)
        target = out / label
        assert target.resolve().is_relative_to(out.resolve()), label
        assert hashlib.sha256(target.read_bytes()).hexdigest() == digest, label
        labels.add(label)
    assert {"profile.json", "per_celltype.csv", "reproducibility/environment.yml"} <= labels


# ---------------------- known answers from outside the repo ---------------- #
def test_bc_reference_values_from_pfister_2013():
    """Known-answer test for Sarle's bimodality coefficient.

    Reference values for BC come from Pfister R., Schwarz K.A., Janczyk M.,
    Dale R., Freeman J.B., "Good things peak in pairs: a note on the bimodality
    coefficient", Frontiers in Psychology 4:700 (2013), which states the
    population BC of the normal distribution as 1/3, of the uniform
    distribution as 5/9 (the bimodality benchmark BC_crit), and of a balanced
    two-point (Bernoulli, p = 0.5) distribution as 1 — its maximum. Expected
    values are those published constants, not anything this repository
    computes.
    """
    rng = np.random.default_rng(3)
    assert bimodality_coefficient(rng.normal(size=200_000)) == pytest.approx(
        1.0 / 3.0, abs=0.01
    )
    assert bimodality_coefficient(np.linspace(0.0, 1.0, 10_000)) == pytest.approx(
        5.0 / 9.0, abs=0.001
    )
    assert bimodality_coefficient([0.0] * 500 + [1.0] * 500) == pytest.approx(
        1.0, abs=0.01
    )


# ------------------------- non-finite / out-of-range ----------------------- #
@pytest.mark.parametrize(
    "bad",
    [
        [1.0, float("nan"), 2.0],
        [1.0, float("inf")],
        [1.0, -1.0, 2.0],
        [float("-inf"), 1.0],
    ],
)
def test_compute_tau_refuses_non_finite_or_negative_means(bad):
    """tau is defined over non-negative, finite pseudobulk means only.

    Dropping a NaN mean silently would compute tau over fewer cell types than
    were reported, and clipping a negative mean to 0 would turn a z-scored
    matrix into a confident tau.
    """
    with pytest.raises(ValueError):
        compute_tau(bad)


def test_compute_tau_all_zero_is_undefined():
    """Every pseudobulk mean zero: x_max is 0, so 1 - x_i/x_max is 0/0.

    Reporting tau = 0.0 ("ubiquitous") for a gene detected in no cell at all is
    a confident answer from no evidence.
    """
    assert np.isnan(compute_tau([0.0, 0.0, 0.0]))


# --------------------------- Hypothesis properties ------------------------- #
@given(
    means=st.lists(
        st.floats(min_value=0.0, max_value=1e6, allow_nan=False, allow_infinity=False)
        | st.just(float("nan"))
        | st.just(float("inf"))
        | st.floats(min_value=-1e6, max_value=-1e-6),
        min_size=2,
        max_size=12,
    )
)
@settings(deadline=None, max_examples=300)
@example(means=[1.0, float("nan")])
@example(means=[1.0, float("inf")])
@example(means=[1.0, -1.0])
@example(means=[0.0, 0.0])
def test_tau_never_returns_a_confident_value_from_unusable_means(means):
    """A tau in [0, 1] is only ever returned from finite, non-negative means.

    Anything else (NaN, infinity, a negative mean) must raise, and an all-zero
    vector must be undefined rather than scored as ubiquitous.
    """
    arr = np.asarray(means, dtype=float)
    usable = bool(np.all(np.isfinite(arr))) and bool(np.all(arr >= 0.0))
    if not usable:
        with pytest.raises(ValueError):
            compute_tau(means)
        return
    tau = compute_tau(means)
    if arr.max() <= 0.0:
        assert np.isnan(tau)
    else:
        assert 0.0 <= tau <= 1.0


# -------------------- end-to-end: unusable atlas values -------------------- #
def _write_atlas(path, column, cell_types):
    import anndata
    import pandas as pd

    X = np.zeros((len(cell_types), 2), dtype=float)
    X[:, 0] = column
    a = anndata.AnnData(X=X)
    a.var_names = ["GENEA", "GENEB"]
    a.obs["cell_type"] = pd.Categorical(list(cell_types))
    a.write_h5ad(path)
    return path


def _run(atlas, out, gene="GENEA"):
    return subprocess.run(
        [
            sys.executable,
            os.path.join(SKILL_DIR, "profiler.py"),
            "--gene",
            gene,
            "--atlas",
            str(atlas),
            "--output",
            str(out),
        ],
        capture_output=True,
        text=True,
    )


_CTS = ["T cells"] * 30 + ["B cells"] * 30


def test_nan_expression_is_refused_by_cell_and_gene(tmp_path):
    """A NaN in X used to reach profile.json as a bare `NaN` token."""
    col = np.ones(60)
    col[35] = np.nan
    atlas = _write_atlas(tmp_path / "nan.h5ad", col, _CTS)
    res = _run(atlas, tmp_path / "out")
    assert res.returncode != 0
    assert "Traceback" not in res.stderr
    assert "GENEA" in res.stderr
    assert "35" in res.stderr
    assert not (tmp_path / "out" / "profile.json").exists()


def test_infinite_expression_is_refused_by_cell_and_gene(tmp_path):
    col = np.ones(60)
    col[40] = np.inf
    atlas = _write_atlas(tmp_path / "inf.h5ad", col, _CTS)
    res = _run(atlas, tmp_path / "out")
    assert res.returncode != 0
    assert "Traceback" not in res.stderr
    assert "GENEA" in res.stderr and "40" in res.stderr


def test_negative_expression_is_refused_not_clipped(tmp_path):
    """A z-scored matrix has negatives; tau over it is meaningless.

    SKILL.md: "Z-scored matrices (with negatives) produce meaningless tau".
    Clipping to zero produced tau = 1.0, "cell-type-specific".
    """
    col = np.concatenate([np.full(30, -1.5), np.full(30, 2.5)])
    atlas = _write_atlas(tmp_path / "z.h5ad", col, _CTS)
    res = _run(atlas, tmp_path / "out")
    assert res.returncode != 0
    assert "Traceback" not in res.stderr
    assert "GENEA" in res.stderr
    assert "log-normalized" in res.stderr or "non-negative" in res.stderr


def test_too_few_cell_types_for_tau_is_not_called_broadly_expressed(tmp_path):
    """Only one cell type survives the 20-cell exclusion -> tau is undefined."""
    cts = ["T cells"] * 40 + ["Rare"] * 5
    col = np.concatenate([np.ones(40), np.full(5, 9.0)])
    atlas = _write_atlas(tmp_path / "thin.h5ad", col, cts)
    res = _run(atlas, tmp_path / "out")
    assert res.returncode == 0, res.stderr
    profile = json.loads((tmp_path / "out" / "profile.json").read_text())
    assert profile["tau"] is None
    assert profile["n_cell_types_used_for_tau"] == 1
    assert profile["interpretation"] != "broadly expressed"
    assert "insufficient" in profile["interpretation"].lower()


def test_gene_detected_in_no_cell_is_not_called_broadly_expressed(tmp_path):
    atlas = _write_atlas(tmp_path / "zero.h5ad", np.zeros(60), _CTS)
    res = _run(atlas, tmp_path / "out")
    assert res.returncode == 0, res.stderr
    profile = json.loads((tmp_path / "out" / "profile.json").read_text())
    assert profile["tau"] is None
    assert profile["low_expression"] is True
    assert profile["interpretation"] != "broadly expressed"


def test_trial_prior_does_not_claim_a_lower_ae_rate_without_tau(tmp_path):
    cts = ["T cells"] * 40 + ["Rare"] * 5
    col = np.concatenate([np.ones(40), np.full(5, 9.0)])
    atlas = _write_atlas(tmp_path / "thin2.h5ad", col, cts)
    out = tmp_path / "out"
    res = subprocess.run(
        [
            sys.executable,
            os.path.join(SKILL_DIR, "profiler.py"),
            "--gene",
            "GENEA",
            "--atlas",
            str(atlas),
            "--trial-prior",
            "--output",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    profile = json.loads((out / "profile.json").read_text())
    assert profile["trial_prior"]["lower_AE_rate"] is None


def test_profile_json_is_strict_json(tmp_path):
    """result/profile JSON must parse under a strict reader (no NaN/Infinity)."""
    atlas = _write_atlas(tmp_path / "ok.h5ad", np.concatenate([np.zeros(30), np.full(30, 2.0)]), _CTS)
    out = tmp_path / "out"
    assert _run(atlas, out).returncode == 0
    text = (out / "profile.json").read_text()

    def _reject(value):
        raise AssertionError(f"non-JSON constant in profile.json: {value}")

    json.loads(text, parse_constant=_reject)
