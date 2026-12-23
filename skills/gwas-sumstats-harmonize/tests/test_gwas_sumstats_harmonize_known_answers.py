"""Known answers for gwas-sumstats-harmonize from outside the code: tool documentation, an
independent implementation of the normal tail (scipy), and hand arithmetic on alleles.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st
from scipy.stats import norm

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_DIR / "workflow" / "scripts"


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lib = _load(SCRIPTS / "lib" / "harmonize_lib.py", "gwas_harmonize_lib_known")
COMP = str.maketrans("ACGT", "TGCA")


def harmonize(tmp_path, header, rows, *args, reference=None, sep="\t", name="in.tsv"):
    src = tmp_path / name
    src.write_text(sep.join(header) + "\n" + "".join(sep.join(map(str, r)) + "\n" for r in rows))
    if reference:
        ref = tmp_path / "ref.tsv"
        ref.write_text("CHR\tBP\tREF\tALT\tAF\n" + "".join("\t".join(map(str, r)) + "\n" for r in reference))
        args = (*args, "--reference", str(ref))
    out = tmp_path / "out"
    p = subprocess.run([sys.executable, str(SKILL_DIR / "gwas_sumstats_harmonize.py"), "--input", str(src), "--output",
                        str(out), "--engine", "python", *args], capture_output=True, text=True)
    if p.returncode:
        return p, None, None
    with open(out / "harmonized" / f"{src.name.split('.')[0]}.tsv", newline="") as fh:
        table = list(csv.DictReader(fh, delimiter="\t"))
    return p, table, json.loads((out / "result.json").read_text())["datasets"][src.name.split(".")[0]]


HEAD = ["SNP", "CHR", "BP", "EA", "NEA", "EAF", "BETA", "SE", "P", "N"]


def panel(k=40, seed=1):
    """A synthetic truth: (rsid, chr, bp, ref, alt, af, beta) with no palindromes."""
    rng = random.Random(seed)
    return [(f"syn{i}", 1, 1000 * (i + 1), *rng.choice([("A", "G"), ("C", "T"), ("G", "T"), ("C", "A")]),
             round(rng.uniform(0.05, 0.95), 3), round(rng.uniform(-0.2, 0.2), 3)) for i in range(k)]


def p_of(z):
    return f"{2 * norm.sf(abs(z)):.4g}"


# --- p-values ------------------------------------------------------------------------------

@pytest.mark.parametrize("z", [0.5, 5.45, 36.9, 37.1, 40, 100])
def test_p_from_z_matches_scipy_beyond_the_float_limit(z):
    """scipy.stats.norm.logsf is an independent implementation of the normal tail."""
    expected = (norm.logsf(z) + math.log(2)) / math.log(10)
    mantissa, _, exponent = lib.p_string(z).partition("e")
    assert math.log10(float(mantissa)) + float(exponent or 0) == pytest.approx(expected, abs=1e-4)


@given(st.floats(0.01, 200))
@example(37.0)
def test_z_and_p_round_trip(z):
    assert lib.abs_z_from_p(lib.p_string(z)) == pytest.approx(z, rel=1e-3, abs=1e-3)


def test_p_derived_from_beta_and_se_keeps_strong_signals(tmp_path):
    """No P column: z = 10 has P = 1.5e-23 (normal table). It came out as 0 and the row was dropped."""
    _, table, res = harmonize(tmp_path, [h for h in HEAD if h != "P"], [["top", 1, 100, "A", "G", .3, .2, .02, 9]])
    assert float(table[0]["P"]) == pytest.approx(1.524e-23, rel=1e-3) and res["dropped"] == {}


def test_se_derived_from_a_p_below_the_float_limit(tmp_path):
    """LOG10P = 349.4374 is z = 40 (norm.logsf(40)), so BETA 0.8 has SE 0.02."""
    log10p = -(norm.logsf(40) + math.log(2)) / math.log(10)
    head = [h for h in HEAD if h not in ("SE", "P")] + ["LOG10P"]
    _, table, res = harmonize(tmp_path, head, [["top", 1, 100, "A", "G", .3, .8, 9, log10p]])
    assert float(table[0]["SE"]) == pytest.approx(0.02, rel=1e-4)
    assert "P_zero_recovered_from_BETA_SE" not in res["derived"]


def test_a_p_printed_as_zero_is_recovered_not_dropped(tmp_path):
    """BETA/SE = 0.8/0.02 = 40, whose P is 7.3e-350. PLINK, SAIGE and others print 0. Dropping the
    row as an invalid P removed the strongest signal of the file."""
    _, table, res = harmonize(tmp_path, HEAD, [["top", 1, 100, "A", "G", .3, .8, .02, 0, 9], ["b", 1, 200, "A", "G", .3, .02, .02, .3173, 9]])
    assert [r["SNP"] for r in table] == ["top", "b"]
    assert table[0]["P"].startswith("7.3") and table[0]["P"].endswith("e-350")
    assert res["derived"]["P_zero_recovered_from_BETA_SE"] == 1


def test_a_zero_p_that_contradicts_beta_is_still_invalid(tmp_path):
    _, table, res = harmonize(tmp_path, HEAD, [["x", 1, 100, "A", "G", .3, .02, .02, 0, 9], ["b", 1, 200, "A", "G", .3, .02, .02, .3173, 9]])
    assert [r["SNP"] for r in table] == ["b"] and res["dropped"] == {"invalid_p": 1}


# --- effects and alleles ---------------------------------------------------------------------

def test_odds_ratio_by_hand(tmp_path):
    """ln(1.25) = 0.223144; z(0.05) = 1.959964; SE = 0.223144 / 1.959964 = 0.113851."""
    _, table, _ = harmonize(tmp_path, ["rsid", "chr", "pos", "effect_allele", "other_allele", "eaf", "OR", "p"],
                            [["a", 1, 100, "A", "G", .3, 1.25, .05]])
    assert float(table[0]["BETA"]) == pytest.approx(0.223144, abs=1e-6)
    assert float(table[0]["SE"]) == pytest.approx(0.113851, abs=1e-6)


@settings(deadline=None, max_examples=60)
@given(st.permutations(range(4)).map(lambda p: p[0]), st.sampled_from([("A", "G"), ("C", "T"), ("AC", "A")]),
       st.floats(0.05, 0.95), st.floats(-1, 1))
def test_every_coding_of_a_variant_aligns_to_the_same_row(coding, alleles, af, beta):
    """Swapping alleles (beta -> -beta, EAF -> 1 - EAF) or reading the other strand describes the
    same association, so all four codings must give the reference one."""
    align = _load(SCRIPTS / "align_reference.py", "gwas_harmonize_align_known").align
    ref, alt = alleles
    ea, nea, b, f = (alt, ref, beta, af) if coding % 2 == 0 else (ref, alt, -beta, 1 - af)
    if coding >= 2:
        ea, nea = ea.translate(COMP)[::-1], nea.translate(COMP)[::-1]
    from collections import Counter
    row = align({"EA": ea, "NEA": nea, "BETA": repr(b), "EAF": repr(f)}, [(ref, alt, "")], Counter())
    assert (row["EA"], row["NEA"]) == (alt, ref)
    assert float(row["BETA"]) == pytest.approx(beta, abs=1e-5) and float(row["EAF"]) == pytest.approx(af, abs=1e-5)


def test_multiallelic_reference_row(tmp_path):
    """A VCF-style reference row 'ALT = G,T  AF = 0.1,0.3' holds two alleles; A>T is the second."""
    _, table, res = harmonize(tmp_path, HEAD, [["a", 1, 100, "C", "A", "", .1, .02, "5.7e-7", 9]], "--palindromic", "none",
                              reference=[[1, 100, "A", "G,C", "0.1,0.3"]])
    assert table[0]["EA"] == "C" and table[0]["EAF"] == "0.3"
    assert res["alignment"]["aligned"] == 1


# --- column detection from tool documentation ---------------------------------------------------

def test_fastgwa_frequency_column():
    """GCTA fastGWA output (https://yanglab.westlake.edu.cn/software/gcta/#fastGWA):
    CHR SNP POS A1 A2 N AF1 BETA SE P, with AF1 the frequency of A1, the effect allele."""
    m = lib.detect_columns("CHR SNP POS A1 A2 N AF1 BETA SE P".split())["mapping"]
    assert (m["EA"], m["EAF"]) == ("A1", "AF1")


def test_bolt_infinitesimal_only():
    """BOLT-LMM manual, output columns: P_BOLT_LMM is absent when only the infinitesimal model ran."""
    m = lib.detect_columns("SNP CHR BP GENPOS ALLELE1 ALLELE0 A1FREQ F_MISS BETA SE P_BOLT_LMM_INF".split())["mapping"]
    assert m["P"] == "P_BOLT_LMM_INF" and m["EA"] == "ALLELE1" and m["BP"] == "BP"


# --- file shapes ------------------------------------------------------------------------------------

ROW = ["rs1", 1, 100, "A", "G", 0.3, 0.1, 0.02, "5.7e-7", 900]


def test_r_write_table_row_names_do_not_shift_columns(tmp_path):
    """R's write.table defaults (?write.table): quoted text, and row names with no header of their own,
    so each data row has one field more than the header."""
    src = tmp_path / "r.txt"
    src.write_text(" ".join(f'"{h}"' for h in HEAD) + "\n" + '"1" "rs1" 1 100 "A" "G" 0.3 0.1 0.02 5.7e-7 900\n')
    header, rows = lib.read_raw(src)
    assert header == HEAD and rows[0][:4] == ["rs1", "1", "100", "A"]


def test_quoted_csv_header(tmp_path):
    src = tmp_path / "r.csv"
    src.write_text(",".join(f'"{h}"' for h in HEAD) + "\n" + ",".join(map(str, ROW)) + "\n")
    assert lib.read_raw(src)[0] == HEAD


def test_ragged_rows_are_refused(tmp_path):
    p, *_ = harmonize(tmp_path, HEAD, [ROW, ROW + ["x", "y"]])
    assert p.returncode == 2 and "more fields than the header" in p.stderr


@pytest.mark.parametrize("content", ["", "SNP\tCHR\tBP\tEA\tNEA\tBETA\tSE\tP\n"])
def test_empty_files_are_refused(tmp_path, content):
    src = tmp_path / "e.tsv"
    src.write_text(content)
    p = subprocess.run([sys.executable, str(SKILL_DIR / "gwas_sumstats_harmonize.py"), "--input", str(src), "--output",
                        str(tmp_path / "o"), "--engine", "python"], capture_output=True, text=True)
    assert p.returncode == 2 and "Traceback" not in p.stderr


# --- warnings that must reach the reader ---------------------------------------------------------------

def test_reversed_effect_allele_is_noticed(tmp_path):
    """EA and NEA columns swapped while BETA and EAF stay: after alignment EAF = 1 - AF for every variant.
    Frequency plots against a reference are the check in Winkler et al. 2014, doi:10.1038/nprot.2014.071."""
    truth = panel()
    ref = [[c, bp, r, a, af] for _, c, bp, r, a, af, _ in truth]
    right = [[s, c, bp, a, r, af, b, .05, p_of(b / .05), 99] for s, c, bp, r, a, af, b in truth]
    wrong = [[s, c, bp, r, a, af, b, .05, p_of(b / .05), 99] for s, c, bp, r, a, af, b in truth]
    (tmp_path / "a").mkdir(), (tmp_path / "b").mkdir()
    assert harmonize(tmp_path / "a", HEAD, right, reference=ref)[2]["warnings"] == []
    p, _, res = harmonize(tmp_path / "b", HEAD, wrong, reference=ref)
    assert any("opposite to the reference" in w for w in res["warnings"])
    assert "opposite to the reference" in p.stderr
    assert "opposite to the reference" in (tmp_path / "b" / "out" / "report.md").read_text()


def test_wrong_build_is_a_warning_in_the_report(tmp_path):
    truth = panel()
    ref = [[c, bp + 37, r, a, af] for _, c, bp, r, a, af, _ in truth]
    rows = [[s, c, bp, a, r, af, b, .05, p_of(b / .05), 99] for s, c, bp, r, a, af, b in truth]
    _, table, res = harmonize(tmp_path, HEAD, rows, reference=ref)
    assert table == []
    assert any("different genome build" in w for w in res["warnings"]) and any("No variant is left" in w for w in res["warnings"])


def test_odds_ratios_in_a_beta_column_are_noticed(tmp_path):
    """OR 1.05 with SE 0.02 is z = 52.5, but the P belongs to ln(1.05)/0.02 = 2.44."""
    rows = [[s, c, bp, a, r, af, round(math.exp(b), 4), .05, p_of(b / .05), 99] for s, c, bp, r, a, af, b in panel()]
    _, _, res = harmonize(tmp_path, HEAD, rows)
    assert any("BETA/SE and P disagree" in w for w in res["warnings"])


def test_maf_under_an_eaf_name_and_percentages_are_noticed(tmp_path):
    rows = [[f"s{i}", 1, 100 + i, "A", "G", round(.01 + i % 49 / 100, 2), .02, .02, .3173, 9] for i in range(120)]
    _, _, res = harmonize(tmp_path, HEAD, rows)
    assert any("minor-allele frequency" in w for w in res["warnings"])
    rows[0][5] = 35
    (tmp_path / "x").mkdir()
    _, table, res = harmonize(tmp_path / "x", HEAD, rows)
    assert any("outside 0 to 1" in w for w in res["warnings"]) and table[0]["EAF"] == ""


# --- outputs -----------------------------------------------------------------------------------------

def test_replay_and_no_absolute_paths(tmp_path):
    _, before, _ = harmonize(tmp_path, HEAD, [ROW], reference=[[1, 100, "G", "A", .3]])
    out = tmp_path / "out"
    for name in ("report.md", "result.json"):
        assert str(tmp_path) not in (out / name).read_text()
    (out / "harmonized" / "in.tsv").unlink()
    p = subprocess.run(["bash", str(out / "reproducibility" / "commands.sh")], cwd="/", capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable, "CLAWBIO_ROOT": str(SKILL_DIR.parents[1])})
    assert p.returncode == 0, p.stderr
    assert (out / "harmonized" / "in.tsv").exists() and before[0]["EA"] == "A"


def test_min_maf_out_of_range(tmp_path):
    assert harmonize(tmp_path, HEAD, [ROW], "--min-maf", "5")[0].returncode == 2


def test_reference_without_the_right_header(tmp_path):
    ref = tmp_path / "r.tsv"
    ref.write_text("chrom,pos\n1,2\n")
    p, *_ = harmonize(tmp_path, HEAD, [ROW], "--reference", str(ref))
    assert p.returncode == 2 and "CHR BP REF ALT" in p.stderr
