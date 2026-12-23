"""Known-answer, property and failure tests for gwas-pipeline.

Where the expected values come from:
- chi-square medians and P-values: scipy.stats (independent of the skill's constants).
- REGENIE file layout and `--cc12`, `--keep`, "missing=NA": the REGENIE documentation and `regenie --help`
  (Mbatchou et al. 2021, doi:10.1038/s41588-021-00870-7).
- Hardy-Weinberg in controls only: Anderson et al. (2010), Nat Protoc 5:1564-1573, doi:10.1038/nprot.2010.116.
- Odds ratio, regression slope: computed here from the simulated genotypes with numpy.

Tests marked `needs_binaries` run the real PLINK2 and REGENIE and are skipped without them. The failure tests use
small stand-in programs, so they run everywhere.
"""

from __future__ import annotations

import gzip
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from scipy import stats

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))
import gwas_pipeline as gp  # noqa: E402

needs_binaries = pytest.mark.skipif(
    not (gp._find_binary("plink2") and gp._find_binary("regenie")), reason="plink2 and/or regenie not installed")

HEADER = "CHROM GENPOS ID ALLELE0 ALLELE1 A1FREQ INFO N TEST BETA SE CHISQ LOG10P EXTRA"


def row(chrom="1", pos=100, vid="v1", beta=0.1, se=0.05, chisq=4.0, log10p=1.34, test="ADD", extra="NA", info="1", n=1000):
    return f"{chrom} {pos} {vid} A G 0.3 {info} {n} {test} {beta} {se} {chisq} {log10p} {extra}"


def write_regenie(path: Path, rows: list[str], header: str = HEADER) -> Path:
    path.write_text("\n".join([header, *rows]) + "\n")
    return path


def run(*args, cwd=None, env=None):
    return subprocess.run([sys.executable, str(SKILL_DIR / "gwas_pipeline.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd, env={**os.environ, **(env or {})})


# --------------------------------------------------------------------------- PLINK files written by hand
def write_plink(prefix: Path, geno: np.ndarray, ids: list[str], chroms=None, pos=None) -> None:
    """Write bed/bim/fam. geno[variant, sample] counts allele G (bim column 5); -1 is missing.

    Codes from the PLINK 1 .bed specification: 00 = two copies of A1 (column 5), 10 = het, 11 = none, 01 = missing.
    """
    m, n = geno.shape
    code = {2: 0b00, 1: 0b10, 0: 0b11, -1: 0b01}
    out = bytearray([0x6C, 0x1B, 0x01])
    for v in range(m):
        for start in range(0, n, 4):
            byte = 0
            for k, g in enumerate(geno[v, start:start + 4]):
                byte |= code[int(g)] << (2 * k)
            out.append(byte)
    prefix.with_name(prefix.name + ".bed").write_bytes(bytes(out))
    chroms = chroms or ["1"] * m
    pos = pos or [10_000 * (i + 1) for i in range(m)]
    prefix.with_name(prefix.name + ".bim").write_text(
        "".join(f"{c}\t{i}\t0\t{p}\tG\tA\n" for c, i, p in zip(chroms, ids, pos)))
    prefix.with_name(prefix.name + ".fam").write_text("".join(f"S{i} S{i} 0 0 2 -9\n" for i in range(n)))


def write_table(path: Path, name: str, values) -> Path:
    path.write_text(f"FID IID {name}\n" + "".join(f"S{i} S{i} {v}\n" for i, v in enumerate(values)))
    return path


@pytest.fixture
def cohort(tmp_path):
    """600 people, 300 null variants, plus variants and one person that QC must treat in a known way."""
    rng = np.random.default_rng(7)
    n = 600
    case = np.array([1] * 300 + [0] * 300)
    geno = rng.binomial(2, rng.uniform(0.15, 0.5, 300)[:, None], (300, n)).astype(int)
    ids = [f"null{i}" for i in range(300)]
    causal = np.where(case == 1, rng.binomial(2, 0.45, n), rng.binomial(2, 0.20, n))
    all_het = np.ones(n, int)
    het_cases = np.where(case == 1, 1, rng.binomial(2, 0.5, n))   # out of equilibrium in cases only
    gappy = np.where(rng.random(n) < 0.2, -1, rng.binomial(2, 0.3, n))
    rare = np.zeros(n, int)
    rare[:4] = 1                                                   # frequency 4/1200
    geno = np.vstack([geno, causal, all_het, het_cases, gappy, rare])
    ids += ["causal", "all_het", "het_in_cases", "gappy", "rare"]
    geno[:150, 599] = -1                                           # last person: about half missing
    write_plink(tmp_path / "geno", geno, ids)
    write_table(tmp_path / "pheno.txt", "T", case)
    return tmp_path, geno, ids, case


# --------------------------------------------------------------------------- reading REGENIE output
def test_columns_are_found_by_name_when_af_cc_adds_columns(tmp_path):
    """With --af-cc REGENIE inserts case/control columns before TEST, moving BETA, SE, CHISQ and LOG10P."""
    header = ("CHROM GENPOS ID ALLELE0 ALLELE1 A1FREQ A1FREQ_CASES A1FREQ_CONTROLS INFO N N_CASES N_CONTROLS TEST "
              "BETA SE CHISQ LOG10P EXTRA")
    f = write_regenie(tmp_path / "a.regenie", ["1 5 v1 A G 0.3 0.4 0.2 0.9 1000 400 600 ADD 0.5 0.1 25 6.2 NA"], header)
    (r,) = gp.parse_regenie_output(f)
    assert (r.n, r.beta, r.se, r.chisq, r.log10p, r.info) == (1000, 0.5, 0.1, 25.0, 6.2, 0.9)


def test_file_without_info_column(tmp_path):
    f = write_regenie(tmp_path / "a.regenie", ["1 5 v1 A G 0.3 1000 ADD 0.5 0.1 25 6.2 NA"], HEADER.replace("INFO ", ""))
    (r,) = gp.parse_regenie_output(f)
    assert (r.n, r.beta, r.info) == (1000, 0.5, None)


def test_variant_with_p_of_one_is_a_tested_variant(tmp_path):
    f = write_regenie(tmp_path / "a.regenie", [row(vid="flat", beta=0, chisq=0, log10p=0), row()])
    assert [r.snp_id for r in gp.parse_regenie_output(f)] == ["flat", "v1"]


def test_other_tests_and_failures_are_counted_not_mixed_in(tmp_path):
    f = write_regenie(tmp_path / "a.regenie", [
        row(), row(vid="dom", test="DOM", log10p=20), row(vid="na", log10p="NA"), row(vid="fail", extra="TEST_FAIL", log10p=30)])
    results, skipped = gp.read_regenie(f)
    assert [r.snp_id for r in results] == ["v1"]
    assert skipped == {"other_tests": 1, "failed_or_missing": 2}


def test_gzipped_results(tmp_path):
    f = tmp_path / "a.regenie.gz"
    f.write_bytes(gzip.compress(f"{HEADER}\n{row()}\n".encode()))
    assert len(gp.parse_regenie_output(f)) == 1


# --------------------------------------------------------------------------- statistics
def res(chrom="1", pos=1, log10p=1.0, chisq=1.0, vid="v"):
    return gp.GWASResult(chrom, pos, vid, "A", "G", 0.3, 100, 0.1, 0.1, chisq, log10p)


def test_lambda_uses_the_median_of_an_even_count():
    """Median of {0.1, 0.2, 0.6, 5} is 0.4, over the chi-square(1) median from scipy."""
    lam = gp.compute_lambda_gc([res(chisq=c) for c in (0.1, 0.2, 0.6, 5)])
    assert lam == pytest.approx(0.4 / stats.chi2.ppf(0.5, 1), rel=1e-5)


def test_lambda_counts_zero_chisq():
    lam = gp.compute_lambda_gc([res(chisq=c) for c in (0, 0, 0.3, 1, 2)])
    assert lam == pytest.approx(0.3 / stats.chi2.ppf(0.5, 1), rel=1e-5)


@given(st.floats(0.5, 3.0))
@settings(max_examples=25, deadline=None)
def test_lambda_recovers_a_known_inflation(factor):
    quantiles = stats.chi2.ppf((np.arange(501) + 0.5) / 501, 1)
    assert gp.compute_lambda_gc([res(chisq=float(q * factor)) for q in quantiles]) == pytest.approx(factor, rel=1e-3)


@pytest.mark.parametrize("log10p,text", [(400, "1.00e-400"), (7.30103, "5.00e-08"), (0, "1.00e+00"), (323.6990, "2.00e-324")])
def test_p_text_does_not_underflow(log10p, text):
    assert res(log10p=log10p).p_text == text


@given(st.floats(1e-4, 300))
@settings(max_examples=100, deadline=None)
def test_p_text_agrees_with_float(log10p):
    r = res(log10p=log10p)
    assert float(r.p_text) == pytest.approx(10 ** -log10p, rel=6e-3)
    assert 1 <= float(r.p_text.split("e")[0]) < 10


def test_one_lead_per_locus():
    """Three hits within 500 kb of the strongest are one locus; another chromosome and a far hit are their own."""
    hits = [res(pos=1_000_000, log10p=20, vid="top"), res(pos=1_400_000, log10p=15), res(pos=600_000, log10p=12),
            res(pos=1_500_001, log10p=9, vid="far"), res(chrom="2", pos=1_000_000, log10p=8, vid="chr2")]
    assert [r.snp_id for r in gp.distance_leads(hits)] == ["top", "far", "chr2"]


@given(st.lists(st.tuples(st.sampled_from("12"), st.integers(1, 5_000_000), st.floats(8, 50)), max_size=40))
@settings(max_examples=60, deadline=None)
def test_leads_are_apart_and_cover_every_hit(items):
    hits = [res(c, p, lp) for c, p, lp in items]
    leads = gp.distance_leads(hits)
    for i, a in enumerate(leads):
        assert all(a.chrom != b.chrom or abs(a.pos - b.pos) > gp.LOCUS_WINDOW for b in leads[i + 1:])
    assert all(any(h.chrom == a.chrom and abs(h.pos - a.pos) <= gp.LOCUS_WINDOW and a.log10p >= h.log10p for a in leads) for h in hits)


def test_manhattan_chromosomes_do_not_overlap():
    results = [res(c, p) for c in ("2", "23", "1", "chr10", "X") for p in (1, 50_000_000, 200_000_000)]
    ordered, xs, ticks = gp.manhattan_layout(results)
    assert xs == sorted(xs)
    assert list(ticks) == ["1", "2", "10", "X"]
    ends = {}
    for r, x in zip(ordered, xs):
        lo, hi = ends.get(gp.chrom_rank(r.chrom), (x, x))
        ends[gp.chrom_rank(r.chrom)] = (min(lo, x), max(hi, x))
    spans = [ends[k] for k in sorted(ends)]
    assert all(a[1] < b[0] for a, b in zip(spans, spans[1:]))


# --------------------------------------------------------------------------- report from a finished REGENIE file
def test_results_only_report(tmp_path):
    rows = [row(pos=1_000_000, vid="lead", beta=0.4, se=0.03, chisq=177.8, log10p=39.9),
            row(pos=1_100_000, vid="friend", beta=0.3, se=0.03, chisq=100, log10p=22.8), row(chrom="2", vid="null")]
    f = write_regenie(tmp_path / "scan.regenie", rows)
    out = tmp_path / "out"
    r = run("--input", f, "--trait", "asthma", "--output", out)
    assert r.returncode == 0, r.stderr
    d = json.loads((out / "result.json").read_text())
    assert (d["total_variants_tested"], d["gws_hits"], d["loci_by_distance"], d["mode"]) == (3, 2, 1, "results-only")
    assert d["top_10"][0]["effect_allele"] == "G"
    text = (out / "report.md").read_text()
    assert "no QC or association test was run here" in text
    assert "1.49 (1.41-1.58)" in text                                # exp(0.4), exp(0.4 -/+ 1.96*0.03)
    assert "friend" not in text and "friend" in (out / "tables/genome_wide_significant.tsv").read_text()
    assert str(tmp_path) not in text + (out / "result.json").read_text()
    for name in ("figures/manhattan.png", "figures/qq_plot.png", "tables/gwas_results.tsv", "tables/lead_variants.tsv",
                 "reproducibility/environment.yml", "reproducibility/checksums.sha256"):
        assert (out / name).stat().st_size > 0


def test_replay_gives_the_same_table(tmp_path):
    f = write_regenie(tmp_path / "my scan.regenie", [row(), row(vid="v2", pos=200, log10p=9)])
    out = tmp_path / "out dir"
    assert run("--input", f, "--output", out).returncode == 0
    before = (out / "tables/gwas_results.tsv").read_bytes()
    (out / "tables/gwas_results.tsv").unlink()
    r = subprocess.run(["bash", str(out / "reproducibility/commands.sh")], capture_output=True, text=True, cwd=tmp_path,
                       env={**os.environ, "CLAWBIO_ROOT": str(SKILL_DIR.parent.parent), "PYTHON": sys.executable})
    assert r.returncode == 0, r.stderr
    assert (out / "tables/gwas_results.tsv").read_bytes() == before


@pytest.mark.parametrize("content,says", [
    ("", "no column"), (HEADER + "\n", "no usable association result"),
    ("#CHROM POS ID REF ALT A1 TEST OBS_CT OR LOG(OR)_SE Z_STAT P\n1 5 v A G G ADD 10 1.1 0.1 1 0.3\n", "gwas-sumstats-harmonize"),
    (HEADER + "\n1 5 v1 A G 0.3\n", "has 6 fields"),
])
def test_unusable_results_file_is_an_error(tmp_path, content, says):
    f = tmp_path / "x.regenie"
    f.write_text(content)
    r = run("--input", f, "--output", tmp_path / "o")
    assert r.returncode == 1 and says in r.stderr and not (tmp_path / "o").exists()


# --------------------------------------------------------------------------- input checks (no binaries needed)
def check(tmp_path, values, trait_type="bt", covar=None, name="T", trait="T", **kw):
    n = len(values)
    write_plink(tmp_path / "g", np.ones((2, n), int), ["a", "b"])
    return gp.check_inputs(tmp_path / "g", None, write_table(tmp_path / "p.txt", name, values), covar, trait_type, trait, **kw)


@pytest.mark.parametrize("values,trait_type,says", [
    ([0, 1, -9, 1], "bt", "-9"), ([1.5, 2.5, -9, 3], "qt", "-9"), ([1.5, 2.5, 3], "bt", "--trait-type qt"),
    ([0, 1, 2], "bt", "not a 0/1"), ([1, 1, 1], "bt", "same value"), (["NA", "NA", "NA"], "qt", "same value"),
    (["case", "control", "case"], "bt", "not a number"),
])
def test_phenotype_that_would_mislead_is_refused(tmp_path, values, trait_type, says):
    with pytest.raises(gp.PipelineError, match=says):
        check(tmp_path, values, trait_type)


def test_minus9_can_be_declared_real(tmp_path):
    assert len(check(tmp_path, [1.5, -9, 3], "qt", minus9_is_value=True).values) == 3


def test_one_two_coding_is_recognised(tmp_path):
    info = check(tmp_path, [1, 2, 1, "NA"])
    assert info.cc12 and info.controls == [("S0", "S0"), ("S2", "S2")]


def test_missing_trait_column_names_the_columns(tmp_path):
    with pytest.raises(gp.PipelineError, match="Columns: T"):
        check(tmp_path, [0, 1], trait="BMI")


def test_samples_that_do_not_match(tmp_path):
    write_plink(tmp_path / "g", np.ones((2, 3), int), ["a", "b"])
    (tmp_path / "p.txt").write_text("FID IID T\n0 S0 1\n0 S1 0\n0 S2 1\n")
    with pytest.raises(gp.PipelineError, match="No sample"):
        gp.check_inputs(tmp_path / "g", None, tmp_path / "p.txt", None, "bt", "T")


def test_duplicate_variant_ids_are_refused(tmp_path):
    write_plink(tmp_path / "g", np.ones((2, 2), int), ["a", "a"])
    with pytest.raises(gp.PipelineError, match="more than once"):
        gp.check_inputs(tmp_path / "g", None, write_table(tmp_path / "p.txt", "T", [0, 1]), None, "bt", "T")


def test_covariate_problems(tmp_path):
    text = write_table(tmp_path / "c.txt", "sex", ["F", "M", "F"])
    with pytest.raises(gp.PipelineError, match="not a number"):
        check(tmp_path, [0, 1, 1], covar=text)
    partial = write_table(tmp_path / "c2.txt", "age", [50, "NA", 60])
    info = check(tmp_path, [0, 1, 1], covar=partial)
    assert any("1 phenotyped sample(s) were dropped" in w for w in info.warnings)
    assert any("principal component" in w for w in info.warnings)
    pcs = write_table(tmp_path / "c3.txt", "PC1", [0.1, 0.2, 0.3])
    assert not check(tmp_path, [0, 1, 1], covar=pcs).warnings


def test_missing_files_and_bad_thresholds(tmp_path):
    r = run("--bed", tmp_path / "nope", "--pheno", tmp_path / "p.txt", "--output", tmp_path / "o")
    assert r.returncode == 1 and "nope.bed" in r.stderr and not (tmp_path / "o").exists()
    assert "--maf must be" in run("--demo", "--maf", "5", "--output", tmp_path / "o").stderr


# --------------------------------------------------------------------------- program failures, with stand-in programs
def fake_bin(tmp_path, plink2: str, regenie: str) -> dict:
    d = tmp_path / "bin"
    d.mkdir()
    for name, body in (("plink2", plink2), ("regenie", regenie)):
        (d / name).write_text("#!/usr/bin/env bash\n" + body)
        (d / name).chmod(0o755)
    return {"PATH": f"{d}:{os.environ['PATH']}"}


def test_failed_program_stops_the_run_and_old_results_are_not_reported(tmp_path, cohort):
    d, *_ = cohort
    out = tmp_path / "out"
    (out / "step2").mkdir(parents=True)
    write_regenie(out / "step2/assoc_out_T.regenie", [row(vid="stale", log10p=50)])
    r = run("--bed", d / "geno", "--pheno", d / "pheno.txt", "--trait", "T", "--output", out,
            env=fake_bin(tmp_path, "echo 'Error: disk full' >&2; exit 3\n", "exit 3\n"))
    assert r.returncode == 1
    assert "disk full" in r.stderr
    assert not (out / "report.md").exists() and "stale" not in r.stdout


def test_missing_programs_say_that_nothing_was_tested(tmp_path):
    r = run("--demo", "--output", tmp_path / "o", env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)})
    if "Required binaries" not in r.stderr:
        pytest.skip("binaries installed in a system location")
    assert r.returncode == 1 and "No association test was run" in r.stderr and not (tmp_path / "o").exists()


# --------------------------------------------------------------------------- the real programs
def tested(out: Path) -> dict[str, dict]:
    lines = (out / "tables/gwas_results.tsv").read_text().splitlines()
    head = lines[0].split("\t")
    return {v["ID"]: v for v in (dict(zip(head, line.split("\t"))) for line in lines[1:])}


@needs_binaries
def test_qc_reaches_the_association_test(cohort):
    """Step 2 must test the QCed variants and samples, not the raw file."""
    d, geno, ids, case = cohort
    out = d / "out"
    r = run("--bed", d / "geno", "--pheno", d / "pheno.txt", "--trait", "T", "--output", out)
    assert r.returncode == 0, r.stderr
    got = tested(out)
    assert {"all_het", "gappy", "rare"}.isdisjoint(got)
    assert {"causal", "het_in_cases"} <= set(got), "het_in_cases is in equilibrium in controls, so it stays"
    assert max(int(v["N"]) for v in got.values()) == 599
    qc = json.loads((out / "result.json").read_text())["qc_summary"]
    assert (qc["variants_before"], qc["samples_before"], qc["samples_after"]) == (305, 600, 599)
    assert qc["variants_after"] == len(got)
    assert (qc["cases"], qc["controls"]) == (300, 299)


@needs_binaries
def test_effect_allele_and_size_match_the_simulated_counts(cohort):
    """BETA is the log odds ratio for allele A1; compared with the allelic odds ratio of the simulated counts."""
    d, geno, ids, case = cohort
    out = d / "out"
    assert run("--bed", d / "geno", "--pheno", d / "pheno.txt", "--trait", "T", "--output", out).returncode == 0
    v = tested(out)["causal"]
    g = geno[ids.index("causal")]
    copies_g = g if v["A1"] == "G" else 2 - g
    fc, fu = copies_g[case == 1].mean() / 2, copies_g[case == 0].mean() / 2
    allelic = math.log(fc * (1 - fu) / (fu * (1 - fc)))
    assert float(v["BETA"]) == pytest.approx(allelic, abs=0.2)
    assert float(v["A1FREQ"]) == pytest.approx(copies_g[:599].mean() / 2, abs=1e-4)
    d2 = json.loads((out / "result.json").read_text())
    assert d2["top_10"][0]["id"] == "causal" and d2["gws_hits"] == 1


@needs_binaries
def test_quantitative_slope_matches_least_squares(cohort):
    d, geno, ids, _ = cohort
    rng = np.random.default_rng(1)
    g = geno[ids.index("causal")]
    y = 0.5 * g + rng.normal(size=len(g))
    write_table(d / "qt.txt", "Q", y)
    r = run("--bed", d / "geno", "--pheno", d / "qt.txt", "--trait", "Q", "--trait-type", "qt", "--output", d / "o")
    assert r.returncode == 0, r.stderr
    v = tested(d / "o")["causal"]
    slope = np.polyfit(g[:599], y[:599], 1)[0] * (1 if v["A1"] == "G" else -1)
    assert float(v["BETA"]) == pytest.approx(slope, abs=0.05)


@needs_binaries
def test_one_two_and_zero_one_coding_agree(cohort):
    d, _, _, case = cohort
    write_table(d / "p12.txt", "T", case + 1)
    for name, pheno in (("a", "pheno.txt"), ("b", "p12.txt")):
        r = run("--bed", d / "geno", "--pheno", d / pheno, "--trait", "T", "--output", d / name)
        assert r.returncode == 0, r.stderr
    assert tested(d / "a") == tested(d / "b")


@needs_binaries
def test_relative_paths_and_bed_suffix(cohort):
    """The example in SKILL.md uses relative paths. REGENIE itself cannot read a prediction list with spaces in it."""
    d, *_ = cohort
    inputs = d / "my data"
    inputs.mkdir()
    for name in ("geno.bed", "geno.bim", "geno.fam", "pheno.txt"):
        (d / name).rename(inputs / name)
    r = run("--bed", "my data/geno.bed", "--pheno", "my data/pheno.txt", "--trait", "T", "--output", "rel out", cwd=d)
    assert r.returncode == 0, r.stderr
    assert (d / "rel out/report.md").exists()


@needs_binaries
def test_variants_without_an_id_are_named_by_position(cohort):
    d, geno, ids, _ = cohort
    write_plink(d / "dots", geno, ["."] * len(ids))
    r = run("--bed", d / "dots", "--pheno", d / "pheno.txt", "--trait", "T", "--output", d / "o")
    assert r.returncode == 0, r.stderr
    assert "1:3010000:A:G" in tested(d / "o")


@needs_binaries
def test_bgen_is_limited_to_samples_that_pass_qc(tmp_path):
    """The example BGEN has 500 people. Dropping 10 from the PLINK file must drop them from the test."""
    data = SKILL_DIR / "example_data"
    drop = tmp_path / "drop.txt"
    drop.write_text("".join(line.split()[0] + " " + line.split()[1] + "\n" for line in (data / "example.fam").read_text().splitlines()[:10]))
    subprocess.run([gp._find_binary("plink2"), "--bfile", str(data / "example"), "--remove", str(drop), "--make-bed",
                    "--out", str(tmp_path / "sub")], check=True, capture_output=True)
    r = run("--bed", tmp_path / "sub", "--bgen", data / "example.bgen", "--pheno", data / "phenotype_bin.txt",
            "--covar", data / "covariates.txt", "--trait", "Y1", "--output", tmp_path / "o")
    assert r.returncode == 0, r.stderr
    assert {int(v["N"]) for v in tested(tmp_path / "o").values()} == {490}
