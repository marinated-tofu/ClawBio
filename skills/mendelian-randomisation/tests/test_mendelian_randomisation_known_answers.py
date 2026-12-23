"""Known answers for mendelian-randomisation, from outside this code.

Main reference: the MendelianRandomization R package vignette, which prints both the data
(LDL cholesterol on coronary heart disease, 28 variants, Waterworth et al.,
doi:10.1161/atvbaha.109.201020) and the output of every estimator on it.
https://cran.r-universe.dev/MendelianRandomization/doc/Vignette_MR.html (read 2026-12-23)
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

import mendelian_randomisation as mr  # noqa: E402

# beta_exposure, se_exposure, beta_outcome, se_outcome
LDL_CHD = [
    (0.0260, 0.004, 0.0677, 0.0286),
    (-0.0440, 0.004, -0.1625, 0.0300),
    (-0.0380, 0.004, -0.1054, 0.0310),
    (-0.0230, 0.003, -0.0619, 0.0243),
    (-0.0170, 0.003, -0.0834, 0.0222),
    (-0.0310, 0.006, -0.1278, 0.0667),
    (-0.0180, 0.004, -0.0408, 0.0373),
    (0.0460, 0.007, 0.0770, 0.0543),
    (0.0590, 0.004, 0.1570, 0.0306),
    (0.0040, 0.003, -0.0305, 0.0236),
    (0.0110, 0.004, 0.0100, 0.0277),
    (-0.0050, 0.005, 0.1823, 0.0403),
    (0.0040, 0.005, -0.0408, 0.0344),
    (0.0220, 0.005, 0.1989, 0.0335),
    (-0.0050, 0.004, 0.0100, 0.0378),
    (-0.0020, 0.004, 0.0488, 0.0292),
    (-0.0020, 0.003, 0.0100, 0.0253),
    (0.0040, 0.004, -0.0408, 0.0319),
    (0.0110, 0.004, -0.0305, 0.0316),
    (0.0090, 0.003, -0.0408, 0.0241),
    (-0.0110, 0.004, -0.0202, 0.0285),
    (-0.0030, 0.003, -0.0619, 0.0217),
    (-0.0120, 0.004, 0.0296, 0.0298),
    (0.0003, 0.003, 0.0677, 0.0239),
    (-0.0150, 0.003, -0.0726, 0.0220),
    (-0.0080, 0.004, -0.0726, 0.0246),
    (0.0090, 0.003, 0.0000, 0.0255),
    (-0.0360, 0.007, 0.0198, 0.0647),
]


def make(rows, **extra):
    return [mr.Instrument(snp=f"snp_{k}", effect_allele="A", other_allele="G", eaf=0.3,
                          beta_exposure=bx, se_exposure=sx, pval_exposure=1e-9,
                          beta_outcome=by, se_outcome=sy, pval_outcome=0.1,
                          f_statistic=(bx / sx) ** 2, **extra)
            for k, (bx, sx, by, sy) in enumerate(rows, 1)]


@pytest.fixture(scope="module")
def ldl():
    return make(LDL_CHD)


# --- published LDL -> CHD results -------------------------------------------------------

def test_ivw_and_cochran_q_match_the_vignette(ldl):
    """Vignette mr_ivw: 2.834, SE 0.530, CI 1.796 to 3.873; Q = 99.5 on 27 df."""
    est = mr.ivw(ldl)
    assert (est.estimate, est.se) == (pytest.approx(2.834, abs=5e-4), pytest.approx(0.530, abs=5e-4))
    assert (est.ci_lower, est.ci_upper) == (pytest.approx(1.796, abs=1e-3), pytest.approx(3.873, abs=1e-3))
    q, p, df = mr.cochran_q(ldl, est)
    assert (q, df) == (pytest.approx(99.53, abs=0.05), 27)
    assert p < 1e-8


def test_egger_matches_the_vignette(ldl):
    """Vignette mr_egger: slope 3.253 (0.770), intercept -0.011 (0.015)."""
    est, intercept, se, _ = mr.mr_egger(ldl)
    assert (est.estimate, est.se) == (pytest.approx(3.253, abs=5e-4), pytest.approx(0.770, abs=5e-4))
    assert (intercept, se) == (pytest.approx(-0.011, abs=5e-4), pytest.approx(0.015, abs=5e-4))


def test_weighted_median_matches_the_vignette(ldl):
    """Vignette mr_median (weighted): 2.683, SE 0.419 from a bootstrap, so the SE has Monte
    Carlo error. Taking the first ratio past half the weight gave 2.661."""
    est = mr.weighted_median(ldl, n_boot=5000)
    assert est.estimate == pytest.approx(2.683, abs=5e-4)
    assert est.se == pytest.approx(0.419, rel=0.05)


def test_i_squared_gx_matches_the_vignette(ldl):
    """Vignette mr_egger prints I^2_GX = 91.9%. Mixed signs in the exposure effects gave 96.5%."""
    assert mr.compute_i_squared_gx(ldl) == pytest.approx(0.919, abs=5e-4)


def test_weighted_mode_is_the_true_maximum_of_the_density(ldl):
    """Vignette mr_mbe: 2.946, read off R's 512-point density grid (step 0.54 on these data).
    Brute force on the same definition gives 2.898 with first-order weights. A 2,000-point
    grid over the range, stretched by snp_24 (ratio 226), gave 2.748."""
    bx, _, by, sy = np.array(LDL_CHD).T
    ratios, w = by / bx, (bx / sy) ** 2
    w = w / w.sum()
    h = mr.mbe_bandwidth(ratios, 1.0)
    grid = np.linspace(-5, 10, 300_001)
    dens = sum(wi * np.exp(-0.5 * ((grid - r) / h) ** 2) for r, wi in zip(ratios, w))
    mode = mr._weighted_mode_point(ratios, w, h)
    assert mode == pytest.approx(grid[dens.argmax()], abs=1e-3)
    assert mode == pytest.approx(2.946, abs=0.54 / 2)


# --- hand arithmetic ---------------------------------------------------------------------

@pytest.mark.parametrize("ratios, expected", [((1, 2, 3), 2.0), ((1, 2, 3, 4), 2.5), ((4, 1, 3, 2), 2.5)])
def test_equal_weights_give_the_ordinary_median(ratios, expected):
    """Bowden et al. 2016: with equal weights the weighted median is the simple median."""
    est = mr.weighted_median(make([(1.0, 0.01, r, 0.1) for r in ratios]))
    assert est.estimate == pytest.approx(expected)


def test_weighted_median_interpolates_between_percentiles():
    """Bowden et al. 2016 by hand: ratios 1, 2, 4 with weights .2, .2, .6 sit at percentiles
    .1, .3, .7, so the 50th lies halfway between 2 and 4."""
    assert mr._interpolated_weighted_median(np.array([4., 1., 2.]), np.array([.6, .2, .2])) == pytest.approx(3.0)


def test_single_instrument_is_the_wald_ratio():
    """by/bx = 0.05/0.1 = 0.5; SE = sy/|bx| = 0.02/0.1 = 0.2."""
    est = mr.ivw(make([(0.1, 0.01, 0.05, 0.02)]))
    assert (est.estimate, est.se) == (pytest.approx(0.5), pytest.approx(0.2))


def test_egger_interval_uses_the_same_t_as_its_p_value():
    """t(0.975, 1 df) = 12.706 (standard t table). At n = 3 a 1.96 interval would exclude
    zero while the p-value says 0.1 or more."""
    est, *_ = mr.mr_egger(make([(0.1, .01, .05, .02), (0.2, .01, .11, .02), (0.4, .01, .19, .02)]))
    assert (est.ci_upper - est.estimate) / est.se == pytest.approx(12.706, abs=1e-3)
    assert (est.ci_lower > 0) == (est.pvalue < 0.05)


# --- properties --------------------------------------------------------------------------

effect = st.floats(0.02, 0.2).flatmap(lambda b: st.sampled_from([b, -b]))
rows_st = st.lists(st.tuples(effect, st.floats(0.002, 0.02), st.floats(-0.1, 0.1), st.floats(0.005, 0.05)),
                   min_size=3, max_size=12)


@settings(deadline=None, max_examples=30)
@given(rows_st, st.data())
@example([(0.1, .01, .05, .02), (0.11, .01, .05, .02), (0.12, .01, .06, .02)], None)
def test_results_do_not_depend_on_allele_coding(rows, data):
    """Naming the other allele negates both effects of a SNP and changes no biology."""
    flips = data.draw(st.lists(st.booleans(), min_size=len(rows), max_size=len(rows))) if data else [True, False, True]
    coded = [(-bx, sx, -by, sy) if f else (bx, sx, by, sy) for (bx, sx, by, sy), f in zip(rows, flips)]
    a, b = make(rows), make(coded)
    assert mr.compute_i_squared_gx(a) == pytest.approx(mr.compute_i_squared_gx(b), abs=1e-9)
    assert mr.ivw(a).estimate == pytest.approx(mr.ivw(b).estimate, abs=1e-9)
    assert mr.weighted_median(a, n_boot=2).estimate == pytest.approx(mr.weighted_median(b, n_boot=2).estimate, abs=1e-9)


@settings(deadline=None, max_examples=50)
@given(st.lists(st.tuples(st.floats(-50, 50), st.floats(0.01, 1)), min_size=2, max_size=15), st.floats(0.05, 3))
def test_mode_beats_every_ratio_and_stays_in_range(pairs, h):
    r = np.array([p[0] for p in pairs])
    w = np.array([p[1] for p in pairs])
    w = w / w.sum()
    dens = lambda x: float(np.sum(w * np.exp(-0.5 * ((x - r) / h) ** 2)))  # noqa: E731
    mode = mr._weighted_mode_point(r, w, h)
    assert r.min() - 1e-9 <= mode <= r.max() + 1e-9
    assert dens(mode) >= max(map(dens, r)) - 1e-9


# --- what the reader is told --------------------------------------------------------------

def run(tmp_path, rows, **extra):
    inst = make(rows, **extra)
    mr.run_pipeline(inst, "X", "Y", tmp_path)
    return json.loads((tmp_path / "result.json").read_text()), (tmp_path / "report.md").read_text()


def test_a_null_result_is_not_called_a_causal_effect(tmp_path):
    """IVW P >= 0.05 does not support an effect (nor its absence)."""
    res, report = run(tmp_path, [(0.10, .01, .004, .03), (0.12, .01, -.005, .03), (0.09, .01, .003, .03), (0.15, .01, .001, .03)])
    assert res["assessment"]["verdict"] == "no_clear_effect"
    assert "no clear evidence of a causal effect" in report
    assert "robust causal" not in report and "suggests a positive" not in report


def test_directional_pleiotropy_blocks_the_robust_conclusion(tmp_path):
    """by = 0.05 + 0.1 * bx exactly: the intercept 0.05 is pleiotropy by construction."""
    rows = [(b, .004, .05 + .1 * b, .004) for b in (.05, .08, .11, .14, .17, .20)]
    res, report = run(tmp_path, rows)
    assert res["sensitivity"]["egger_intercept"] == pytest.approx(0.05, abs=1e-6)
    assert res["assessment"]["verdict"] == "questionable"
    assert "Directional pleiotropy" in report and "robust causal" not in report


def test_all_weak_instruments_block_the_robust_conclusion(tmp_path):
    """F = (0.02/0.01)^2 = 4, under the Staiger and Stock value of 10."""
    res, report = run(tmp_path, [(.02 + .0001 * k, .01, .01, .002) for k in range(6)])
    assert res["sensitivity"]["n_weak"] == 6
    assert "Every instrument is weak" in report and "robust causal" not in report


def test_non_significant_steiger_is_not_confirmed():
    """Equal z on both sides with equal n is no difference in variance explained: P = 1."""
    inst = make([(0.1, .01, .0999, .01)] * 3, n_exposure=10_000, n_outcome=10_000)
    correct, p, _ = mr.steiger_test(inst)
    assert p > 0.9
    assert "not resolved" in mr._steiger_interpretation(correct, p, markdown=False)


def test_leave_one_out_is_written_and_flags_the_driving_snp(tmp_path):
    """One SNP carries the whole effect; the other three have an outcome effect of 0."""
    res, _ = run(tmp_path, [(.1, .005, 0., .01), (.1, .005, 0., .01), (.1, .005, 0., .01), (.3, .005, .3, .01)])
    lines = (tmp_path / "tables" / "leave_one_out.tsv").read_text().splitlines()
    assert len(lines) == 5
    assert lines[4].split("\t")[:2] == ["snp_4", "0.000000"]
    assert any("snp_4" in c for c in res["assessment"]["concerns"])


# --- input checks ------------------------------------------------------------------------

def doc(**change):
    rows = [{"SNP": f"snp_{k}", "effect_allele": "a", "other_allele": "g", "eaf": 0.3,
             "beta_exposure": 0.1 + k / 100, "se_exposure": 0.01, "pval_exposure": 1e-20,
             "beta_outcome": 0.05, "se_outcome": 0.02, "pval_outcome": 0.0124} for k in range(4)]
    for key, value in change.items():
        if value is ...:
            rows[1].pop(key)
        else:
            rows[1][key] = value
    return {"exposure": "X", "outcome": "Y", "instruments": rows}


def test_f_statistic_is_computed_not_trusted():
    """F = (0.11/0.01)^2 = 121. A supplied 5000 must not hide a weak instrument."""
    inst, _, _, notes = mr.parse_instruments(doc(f_statistic=5000))
    assert inst[1].f_statistic == pytest.approx(121)
    assert any("f_statistic" in n for n in notes)


@pytest.mark.parametrize("change, message", [
    ({"beta_exposure": 0}, "beta_exposure"), ({"beta_outcome": float("nan")}, "beta_outcome"),
    ({"beta_outcome": None}, "beta_outcome"), ({"beta_outcome": ...}, "beta_outcome"),
    ({"se_outcome": 0}, "se_outcome"), ({"se_exposure": -0.01}, "se_exposure"),
    ({"pval_outcome": 1.2}, "pval_outcome"), ({"eaf": 30}, "eaf"), ({"other_allele": "A"}, "alleles"),
    ({"SNP": "snp_0"}, "Repeated"), ({"n_exposure": 0}, "n_exposure"),
    ({"effect_allele_outcome": "G", "other_allele_outcome": "A"}, "not harmonised"),
])
def test_unusable_input_is_refused(change, message):
    with pytest.raises(mr.InstrumentError, match=message):
        mr.parse_instruments(doc(**change))


def test_odds_ratios_passed_as_log_odds_are_refused():
    """OR 1.05 with SE 0.02 and P 0.0147: ln(1.05)/0.02 = 2.44 gives that P, 1.05/0.02 = 52.5 does not."""
    d = doc()
    for row in d["instruments"]:
        row.update(beta_outcome=1.05, se_outcome=0.02, pval_outcome=0.0147)
    with pytest.raises(mr.InstrumentError, match="odds ratio"):
        mr.parse_instruments(d)
    for row in d["instruments"]:
        row["beta_outcome"] = math.log(1.05)
    mr.parse_instruments(d)


@pytest.mark.parametrize("a, b, eaf, ambiguous", [
    ("a", "t", 0.5, True), ("C", "G", 0.45, True), ("A", "T", 0.2, False), ("A", "G", 0.5, False), ("A", "T", None, True)])
def test_palindromic_ambiguity(a, b, eaf, ambiguous):
    """A/T and C/G read the same on both strands; near 50% or with no frequency they cannot be resolved."""
    inst, *_ = mr.parse_instruments(doc(effect_allele=a, other_allele=b, eaf=eaf))
    assert inst[1].palindromic_ambiguous is ambiguous


def test_nearby_and_subthreshold_instruments_are_noted():
    d = doc(pval_exposure=1e-5)
    for row, pos in zip(d["instruments"], (100, 200, 9_000_000, 90_000_000)):
        row.update(chr=1, pos=pos)
    text = " ".join(mr.parse_instruments(d)[3])
    assert "snp_0 and snp_1" in text and "snp_2" not in text
    assert "not genome-wide significant" in text


def cli(*args):
    return subprocess.run([sys.executable, str(SKILL_DIR / "mendelian_randomisation.py"), *map(str, args)],
                          capture_output=True, text=True)


@pytest.mark.parametrize("content", [None, "not json", "[]", '{"instruments": [{"SNP": "rs1"}]}'])
def test_cli_bad_input_exits_cleanly_and_writes_nothing(tmp_path, content):
    f = tmp_path / "in.json"
    if content is not None:
        f.write_text(content)
    p = cli("--input", f, "--output", tmp_path / "out")
    assert p.returncode == 2 and "Traceback" not in p.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("flag", ["--input", "--instruments"])
def test_cli_writes_every_documented_file_and_replays(tmp_path, flag):
    f, out = tmp_path / "in.json", tmp_path / "out"
    f.write_text(json.dumps(doc()))
    p = cli(flag, f, "--output", out)
    assert p.returncode == 0, p.stderr
    for name in ("report.md", "result.json", "tables/mr_results.tsv", "tables/sensitivity.tsv",
                 "tables/harmonised_instruments.tsv", "tables/leave_one_out.tsv", "figures/scatter.png",
                 "figures/forest.png", "figures/funnel.png", "figures/leave_one_out.png",
                 "reproducibility/commands.sh", "reproducibility/environment.yml",
                 "reproducibility/checksums.sha256", "reproducibility/software_versions.json"):
        assert (out / name).stat().st_size, name
    assert json.loads((out / "result.json").read_text())["mode"] == "user"
    (out / "report.md").unlink()
    assert subprocess.run(["bash", str(out / "reproducibility" / "commands.sh")], cwd=tmp_path,
                          env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable, "CLAWBIO_ROOT": str(SKILL_DIR.parents[1])},
                          capture_output=True).returncode == 0
    assert (out / "report.md").exists()


def test_demo_says_it_is_synthetic(tmp_path):
    assert cli("--demo", "--output", tmp_path).returncode == 0
    assert "synthetic" in (tmp_path / "report.md").read_text()
