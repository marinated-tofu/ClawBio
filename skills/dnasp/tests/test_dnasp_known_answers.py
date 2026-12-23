"""Values worked out from the published definitions, not from DnaSP or from this code.

- pi, k, S, theta-W, Tajima's D: Tajima (1989) Genetics 123:585-595; brute-force pair counts below.
- Fst: Hudson, Slatkin and Maddison (1992) Genetics 132:583-589, Fst = 1 - Hw/Hb. The estimate can be negative.
- McDonald and Kreitman (1991) Nature 351:652-654, Adh in Drosophila: 7 and 17 fixed, 2 and 42 polymorphic
  (replacement, synonymous). alpha = 1 - (17*2)/(7*42).
- Fisher's exact test is compared with SciPy.
"""
from __future__ import annotations

import gzip
import itertools
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st
from scipy.stats import fisher_exact

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))
import dnasp  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, str(SKILL / "dnasp.py"), *map(str, args)], capture_output=True, text=True)


def fasta(path, seqs):
    path.write_text("".join(f">{n}\n{s}\n" for n, s in seqs.items()))
    return path


alignments = st.integers(3, 8).flatmap(lambda n: st.integers(1, 25).flatmap(
    lambda length: st.lists(st.text("ACGT", min_size=length, max_size=length), min_size=n, max_size=n)))


@given(alignments)
@settings(max_examples=150, deadline=None)
def test_diversity_matches_brute_force(seqs):
    n, length = len(seqs), len(seqs[0])
    pairs = list(itertools.combinations(seqs, 2))
    k = sum(sum(a != b for a, b in zip(x, y)) for x, y in pairs) / len(pairs)
    s = sum(len(set(col)) > 1 for col in zip(*seqs))
    assert dnasp.compute_k(seqs) == pytest.approx(k)
    assert dnasp.compute_segregating(seqs)[0] == s
    a1 = sum(1 / i for i in range(1, n))
    assert dnasp.watterson_theta(s, n, length)[1] == pytest.approx(s / a1 / length)
    assert dnasp.compute_haplotypes(seqs)[1] == pytest.approx(sum(x != y for x, y in pairs) / len(pairs))
    if s and n > 3:
        a2 = sum(1 / i**2 for i in range(1, n))
        c1 = (n + 1) / (3 * (n - 1)) - 1 / a1
        c2 = 2 * (n * n + n + 3) / (9 * n * (n - 1)) - (n + 2) / (a1 * n) + a2 / a1**2
        var = c1 / a1 * s + c2 / (a1**2 + a2) * s * (s - 1)
        assert dnasp.tajima_d(k, s, n) == pytest.approx((k - s / a1) / math.sqrt(var))


@given(st.tuples(*[st.integers(0, 40)] * 4))
@settings(max_examples=150, deadline=None)
def test_fisher_matches_scipy(t):
    a, b, c, d = t
    assert dnasp._fisher_exact_2x2(a, b, c, d) == pytest.approx(fisher_exact([[a, b], [c, d]])[1], rel=1e-6)


def test_adh_table_of_mcdonald_and_kreitman():
    assert dnasp._fisher_exact_2x2(2, 7, 42, 17) == pytest.approx(fisher_exact([[2, 7], [42, 17]])[1])
    assert dnasp._fisher_exact_2x2(2, 7, 42, 17) < 0.01


def test_fst_by_hand_and_negative_when_groups_are_mixed():
    """A = {AA, TT}, B = {AA, TT}: within 2/2 = 1, between (0+2+2+0)/4/2 = 0.5, Fst = 1 - 1/0.5 = -1."""
    assert dnasp.compute_fst({"A": ["AA", "TT"], "B": ["AA", "TT"]}).fst_pairwise[("A", "B")] == pytest.approx(-1)
    """A = {AAAA, AAAT}, B = {TTTA, TTTT}: within 1/4, between (3+4+4+3)/4/4 = 0.875, Fst = 1 - 0.25/0.875."""
    got = dnasp.compute_fst({"A": ["AAAA", "AAAT"], "B": ["TTTA", "TTTT"]})
    assert got.fst_pairwise[("A", "B")] == pytest.approx(1 - 0.25 / 0.875)


def test_fst_needs_two_sequences_per_population(tmp_path):
    """Diversity within one sequence is undefined. It was taken as 0, which gave Fst 0.8 here."""
    aln = fasta(tmp_path / "a.fa", {"a": "ACGTACGTAC", "b": "ACGTACGCAC", "c": "AAGTACGCAC", "d": "ATTTACGCAT"})
    (tmp_path / "p.txt").write_text("a\tX\nb\tX\nc\tX\nd\tY\n")
    done = run("--input", aln, "--pop-file", tmp_path / "p.txt", "--analysis", "fst", "--output", tmp_path / "o")
    assert done.returncode == 0, done.stderr
    assert "0.8000" not in done.stdout and "Y" in done.stderr and "two sequences" in done.stderr
    assert dnasp.compute_fst({"X": ["AC", "AT"], "Y": ["GG"]}).fst_pairwise[("X", "Y")] is None


def test_no_shared_column_is_an_error_not_zero_diversity(tmp_path):
    aln = fasta(tmp_path / "a.fa", {"a": "ACGTACGTAC", "b": "ACGTACGCAC", "c": "AAGTACGCAC", "empty_one": "-" * 10})
    done = run("--input", aln, "--output", tmp_path / "o")
    assert done.returncode != 0 and "empty_one" in done.stderr
    assert not (tmp_path / "o" / "report.md").exists()


def test_one_gappy_sequence_that_removes_most_columns_is_named(tmp_path):
    aln = fasta(tmp_path / "a.fa", {"a": "ACGTACGTAC", "b": "ACGTACGCAC", "c": "AAGTACGCAC", "short": "AC" + "-" * 8})
    done = run("--input", aln, "--output", tmp_path / "o")
    assert done.returncode == 0
    assert "short" in done.stderr and "2 of 10" in done.stderr
    assert "2 of 10" in (tmp_path / "o" / "report.md").read_text()


def test_names_missing_from_the_population_file_are_named(tmp_path):
    aln = fasta(tmp_path / "a.fa", {"a": "ACGTACGTAC", "b": "ACGTACGCAC", "c": "AAGTACGCAC", "c2": "AAGTACGCAC", "d": "ATTTACGCAT"})
    (tmp_path / "p.txt").write_text("a\tX\nb\tX\nc\tY\nc2\tY\nD\tY\n")
    done = run("--input", aln, "--pop-file", tmp_path / "p.txt", "--analysis", "fst", "--output", tmp_path / "o")
    assert done.returncode == 0
    warning = [line for line in done.stderr.splitlines() if "population" in line]
    assert any(" d" in w for w in warning) and any("D" in w for w in warning)


VCF = ("##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\ts1\ts2\ts3\n"
       "1\t10\t.\tA\tG\t.\tPASS\t.\tGT\t0|1\t{first}\t0|0\n1\t20\t.\tC\tT\t.\tPASS\t.\tGT\t0|1\t1|1\t0|0\n"
       "1\t30\t.\tC\tT\t.\tPASS\t.\tGT\t0|1\t1|1\t0|1\n")


def test_a_sample_left_out_of_a_vcf_is_named(tmp_path):
    """DnaSP keeps the samples called at the first record of a chromosome. The run used to say "3 samples" for two."""
    (tmp_path / "v.vcf").write_text(VCF.format(first="./."))
    done = run("--vcf", tmp_path / "v.vcf", "--output", tmp_path / "o")
    assert done.returncode == 0 and "s2" in done.stderr
    assert "s2" in (tmp_path / "o" / "report.md").read_text()


def test_gzipped_vcf_gives_the_same_numbers(tmp_path):
    text = VCF.format(first="1|1")
    (tmp_path / "v.vcf").write_text(text)
    (tmp_path / "v.vcf.gz").write_bytes(gzip.compress(text.encode()))
    got = []
    for name in ("v.vcf", "v.vcf.gz"):
        out = tmp_path / ("o_" + name)
        done = run("--vcf", tmp_path / name, "--output", out)
        assert done.returncode == 0, done.stderr
        got.append(json.loads((out / "summary.json").read_text())["global"])
    assert got[0] == got[1]
