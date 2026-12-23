"""Known answers for fine-mapping that do not come from this code: hand arithmetic on the
Bayes factor in Wakefield 2008, and results that must hold by symmetry in any correct method.
"""
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

import fine_mapping  # noqa: E402
from fine_mapping_core.abf import compute_abf  # noqa: E402
from fine_mapping_core.io import ld_mismatch_warning, load_ld, load_sumstats  # noqa: E402

needs_jax = pytest.mark.skipif(importlib.util.find_spec("jax") is None, reason="needs jax (uv sync --extra fine-mapping)")


def write(tmp_path, df, name="s.tsv"):
    path = tmp_path / name
    df.to_csv(path, sep="\t", index=False)
    return path


def locus(z, **cols):
    k = len(z)
    return pd.DataFrame({"rsid": [f"syn{i}" for i in range(k)], "chr": "1", "pos": range(1000, 1000 + 100 * k, 100),
                         "z": z, "se": 0.1, "n": 10_000, **cols})


# --- ABF -----------------------------------------------------------------------------------

def test_abf_two_variants_by_hand():
    """Wakefield 2008 (doi:10.1093/ije/dym257): BF for association = sqrt(1-r) exp(r z^2 / 2),
    r = W/(V+W). With V = 0.01 and W = 0.04, r = 0.8. For z = 5 and 3 the square roots cancel,
    the log ratio is 0.8 * (25 - 9) / 2 = 6.4, and PIP_1 = 1 / (1 + e^-6.4) = 0.998341."""
    pip = compute_abf(locus([5.0, 3.0]), w=0.04)
    assert pip[0] == pytest.approx(0.998341, abs=1e-6)


def test_abf_standard_error_matters_by_hand():
    """Same z = 4. V1 = 0.01 (r = .8), V2 = 0.04 (r = .5): ln BF = .5 ln .2 + 6.4 = 5.59528 and
    .5 ln .5 + 4 = 3.65343. PIP_1 = 1 / (1 + e^-1.94185) = 0.87456."""
    df = locus([4.0, 4.0])
    df["se"] = [0.1, 0.2]
    assert compute_abf(df, w=0.04)[0] == pytest.approx(0.87456, abs=1e-5)


@settings(deadline=None)
@given(st.lists(st.floats(-40, 40), min_size=1, max_size=30), st.randoms())
def test_abf_is_a_distribution_and_ignores_order_and_sign(z, rnd):
    pip = compute_abf(locus(z))
    assert pip.sum() == pytest.approx(1) and (pip >= 0).all()
    order = list(range(len(z)))
    rnd.shuffle(order)
    assert compute_abf(locus([-z[i] for i in order])) == pytest.approx(pip[order])


# --- SuSiE and SuSiE-inf ---------------------------------------------------------------------

def twin_locus(k=30):
    """One signal carried equally by two variants in perfect LD, the rest independent."""
    R = np.eye(k)
    R[3, 4] = R[4, 3] = 1.0
    z = np.linspace(-1, 1, k)
    z[3] = z[4] = 9.0
    return z, R


@needs_jax
@pytest.mark.parametrize("method", ["susie", "susie-inf"])
def test_perfect_ld_twins_share_the_probability(tmp_path, method):
    """No data can tell two perfectly correlated variants apart, so each gets 0.5
    (Wang et al. 2020, doi:10.1111/rssb.12388, section 1)."""
    z, R = twin_locus()
    np.save(tmp_path / "ld.npy", R)
    res = fine_mapping.run_finemapping(write(tmp_path, locus(z)), tmp_path / "ld.npy", tmp_path / "o",
                                       method=method, make_figures=False)
    assert res["n_credible_sets"] == 1
    cs = res["credible_sets"][0]
    assert {v["rsid"] for v in cs["variants"]} == {"syn3", "syn4"}
    assert [v["pip"] for v in cs["variants"]] == pytest.approx([0.5, 0.5], abs=0.02)


@needs_jax
@pytest.mark.parametrize("method", ["susie", "susie-inf"])
def test_null_locus_has_no_credible_set_and_no_lead(tmp_path, method):
    """z between -1 and 1 everywhere: there is nothing to find."""
    np.save(tmp_path / "ld.npy", np.eye(30))
    res = fine_mapping.run_finemapping(write(tmp_path, locus(np.linspace(-1, 1, 30))), tmp_path / "ld.npy",
                                       tmp_path / "o", method=method, make_figures=False)
    assert res["n_credible_sets"] == 0
    assert any("genome-wide" in w for w in res["warnings"])
    assert res["lead_rsid"] is None and res["pip_above_0_1"] == 0
    assert "none (every PIP is 0)" in (tmp_path / "o" / "report.md").read_text()


def test_susie_inf_finds_both_simulated_causal_variants(tmp_path):
    """The demo locus is simulated with effects at index 60 and 140."""
    df, R = fine_mapping.make_demo_data()
    np.save(tmp_path / "ld.npy", R)
    res = fine_mapping.run_finemapping(write(tmp_path, df), tmp_path / "ld.npy", tmp_path / "o",
                                       method="susie-inf", make_figures=False)
    assert {cs["lead_rsid"] for cs in res["credible_sets"]} == {"rs_demo_0061", "rs_demo_0141"}
    assert "SuSiE-inf" in (tmp_path / "o" / "report.md").read_text()


# --- warnings the reader needs -----------------------------------------------------------------

def test_abf_on_a_null_locus_says_the_set_is_not_a_signal(tmp_path):
    """P = 5e-8 is |z| = 5.45. ABF conditions on one causal variant, so it always returns a set."""
    res = fine_mapping.run_finemapping(write(tmp_path, locus([0.5, -1.0, 1.2])), None, tmp_path / "o", make_figures=False)
    assert any("not evidence of a signal" in w for w in res["warnings"])
    assert "not evidence of a signal" in (tmp_path / "o" / "report.md").read_text()


def test_flipped_allele_against_the_ld_matrix_is_reported():
    """r = 0.95 with a z = 10 lead predicts z = 9.5. An observed -9.5 is an allele coded the other way."""
    R = np.array([[1, .95, 0], [.95, 1, 0], [0, 0, 1.]])
    assert ld_mismatch_warning(np.array([10, 9.5, 0.3]), R) is None
    assert "opposite direction" in ld_mismatch_warning(np.array([10, -9.5, 0.3]), R)


def test_assumed_sample_size_is_reported_and_can_be_given(tmp_path):
    path = write(tmp_path, locus([7., 2.]).drop(columns=["n", "se"]))
    res = fine_mapping.run_finemapping(path, None, tmp_path / "a", make_figures=False)
    assert any("10,000 was assumed" in w for w in res["warnings"])
    res = fine_mapping.run_finemapping(path, None, tmp_path / "b", make_figures=False, n=100)
    assert not any("assumed" in w for w in res["warnings"])
    # V = 1/100, W = 0.04: r = .8, log ratio .8 * (49 - 4) / 2 = 18
    assert res["lead_pip"] == pytest.approx(1 / (1 + math.exp(-18)))


# --- input -------------------------------------------------------------------------------------

@pytest.mark.parametrize("chrom, start, end, expected", [
    ("1", None, None, ["a", "b"]), ("chr1", None, None, ["a", "b"]), (None, 150, None, ["b", "c"]),
    ("1", None, 150, ["a"]), ("1", 150, 250, ["b"])])
def test_every_window_bound_is_applied(tmp_path, chrom, start, end, expected):
    """--chr alone used to be ignored without a word, so a whole genome went in as one locus."""
    df = pd.DataFrame({"rsid": list("abc"), "chr": ["chr1", "1", "2"], "pos": [100, 200, 300], "z": [1., 2., 3.]})
    assert list(load_sumstats(write(tmp_path, df), chr_=chrom, start=start, end=end)["rsid"]) == expected


def test_float_chromosomes_still_match(tmp_path):
    """One blank chromosome makes pandas read the column as 1.0, which is still chromosome 1."""
    path = tmp_path / "s.tsv"
    path.write_text("rsid\tchr\tpos\tz\na\t1\t100\t1\nb\t\t200\t2\n")
    assert list(load_sumstats(path, chr_="1")["rsid"]) == ["a"]


def test_plink_style_hash_header_is_the_header(tmp_path):
    path = tmp_path / "s.txt"
    path.write_text("##meta\n#CHROM\tPOS\tID\tBETA\tSE\tP\tOBS_CT\n1\t100\trs1\t0.2\t0.1\t0.0455\t500\n1\t200\trs2\t0.1\t0.1\t0.317\t500\n")
    df = load_sumstats(path)
    assert list(df["rsid"]) == ["rs1", "rs2"]
    assert df["z"].tolist() == pytest.approx([2.0, 1.0]) and df["n"].tolist() == [500, 500]


def test_text_in_numeric_columns_is_dropped_and_counted(tmp_path):
    path = tmp_path / "s.tsv"
    path.write_text("rsid\tbeta\tse\na\t0.2\t0.1\nb\t.\t0.1\nc\t0.1\t0\nd\t0.1\t-0.1\n")
    df = load_sumstats(path)
    assert list(df["rsid"]) == ["a"]
    assert "3 of 4 rows" in df.attrs["notes"][0]


def test_shared_rsids_are_told_apart(tmp_path):
    """Two alleles at one site share an rsid. Only the one with the signal belongs to the set."""
    df = locus([9., 0., 0.], a1=["A", "C", "G"], a2="T")
    df["rsid"], df["pos"] = ["rs1", "rs1", "rs2"], [100, 100, 200]
    res = fine_mapping.run_finemapping(write(tmp_path, df), None, tmp_path / "o", make_figures=False)
    assert res["lead_rsid"] == "rs1_1:100:A:T"
    pips = pd.read_csv(tmp_path / "o" / "tables" / "pips.tsv", sep="\t")
    assert pips["cs_membership"].notna().sum() == 1


def test_repeated_rows_are_refused(tmp_path):
    df = pd.concat([locus([9., 1.])] * 2)
    with pytest.raises(ValueError, match="more than once"):
        load_sumstats(write(tmp_path, df))


def test_odds_ratios_as_beta_are_refused(tmp_path):
    """OR 1.05 with SE 0.02: ln(1.05)/0.02 = 2.44, P = 0.0147. 1.05/0.02 = 52.5 is not that P."""
    df = pd.DataFrame({"rsid": ["a", "b"], "beta": [1.05, 1.05], "se": 0.02, "p": 0.0147})
    with pytest.raises(ValueError, match="odds ratio"):
        load_sumstats(write(tmp_path, df))
    df["beta"] = math.log(1.05)
    assert len(load_sumstats(write(tmp_path, df))) == 2


@pytest.mark.parametrize("R, message", [
    ([[1, np.nan], [np.nan, 1]], "missing"), ([[4, 1], [1, 4]], "not a correlation"), ([[1, 0], [0.9, 1]], "not symmetric")])
def test_unusable_ld_is_refused(tmp_path, R, message):
    np.save(tmp_path / "ld.npy", np.array(R, dtype=float))
    with pytest.raises(ValueError, match=message):
        load_ld(tmp_path / "ld.npy", 2)


@pytest.mark.parametrize("row_names", [True, False])
def test_named_ld_is_put_in_sumstats_order(tmp_path, row_names):
    R = pd.DataFrame([[1, .1, .2], [.1, 1, .3], [.2, .3, 1]], columns=list("abc"), index=list("abc"))
    R.to_csv(tmp_path / "ld.tsv", sep="\t", index=row_names)
    notes = []
    out = load_ld(tmp_path / "ld.tsv", 3, rsids=["c", "a", "b"], notes=notes)
    assert out[0].tolist() == [1, .2, .3] and out[1, 2] == .1
    assert "order" in notes[0]
    assert load_ld(tmp_path / "ld.tsv", 2, rsids=["c", "a"])[0, 1] == .2


def test_named_ld_missing_a_variant_is_refused(tmp_path):
    pd.DataFrame(np.eye(2), columns=["a", "x"]).to_csv(tmp_path / "ld.tsv", sep="\t", index=False)
    with pytest.raises(ValueError, match="no row for"):
        load_ld(tmp_path / "ld.tsv", 2, rsids=["a", "b"])


def test_r_squared_matrix_is_questioned(tmp_path):
    idx = np.arange(12)
    r = 0.9 ** np.abs(idx[:, None] - idx) * (-1.0) ** (idx[:, None] + idx)
    for name, matrix, warned in (("r", r, False), ("r2", r ** 2, True)):
        np.save(tmp_path / f"{name}.npy", matrix)
        notes = []
        load_ld(tmp_path / f"{name}.npy", 12, notes=notes)
        assert bool(notes) is warned


# --- command line -------------------------------------------------------------------------------

def cli(*args):
    return subprocess.run([sys.executable, str(SKILL_DIR / "fine_mapping.py"), *map(str, args)], capture_output=True, text=True)


@pytest.mark.parametrize("flag", ["--input", "--sumstats"])
def test_cli_runs_and_hides_the_input_path(tmp_path, flag):
    path = write(tmp_path, locus([8., 1., 0.], p=[1.2e-15, 0.32, 1.0]))
    out = tmp_path / "o"
    p = cli(flag, path, "--output", out)
    assert p.returncode == 0, p.stderr
    for name in ("report.md", "fine_mapping.json", "result.json", "figures/pip_locus_plot.png",
                 "figures/regional_association.png", "tables/pips.tsv", "tables/credible_sets.tsv"):
        assert (out / name).stat().st_size, name
    assert str(tmp_path) not in (out / "report.md").read_text()
    assert json.loads((out / "result.json").read_text())["version"] == fine_mapping.SKILL_VERSION


@pytest.mark.parametrize("args", [["--sumstats", "missing.tsv"], ["--sumstats", "S", "--method", "susie"],
                                  ["--sumstats", "S", "--n", "0"], ["--sumstats", "S", "--chr", "9"]])
def test_cli_errors_are_messages_and_write_nothing(tmp_path, args):
    path = write(tmp_path, locus([8., 1.]))
    p = cli(*[str(path) if a == "S" else a for a in args], "--output", tmp_path / "o")
    assert p.returncode == 2 and p.stderr.startswith("Error:") and "Traceback" not in p.stderr
    assert not (tmp_path / "o").exists()


def test_purity_filter_keeps_a_set_in_strong_ld():
    """Purity is the smallest |r| between two DIFFERENT members (Wang et al. 2020, section 3.2):
    0.9 here, above the 0.5 threshold. The diagonal does not count."""
    from fine_mapping_core.susie_inf import cred_inf
    R = np.array([[1, .9, 0], [.9, 1, 0], [0, 0, 1.]])
    assert cred_inf(np.array([[.5], [.5], [0.]]), R) == [[0, 1]]
    assert cred_inf(np.array([[.5], [0.], [.5]]), R) == []
