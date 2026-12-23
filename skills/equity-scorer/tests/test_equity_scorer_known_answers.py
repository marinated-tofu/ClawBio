"""
test_equity_scorer_known_answers.py — expected values from outside the code.

The population-genetics expectations are hand-computed from the definitions the
skill names in its own docstrings: Nei's GST (Nei M, "Analysis of gene diversity
in subdivided populations", PNAS 1973;70:3321-3323) and the HEIM formula printed
in SKILL.md. The file-format expectations come from what SKILL.md and AGENTS.md
promise the skill accepts.
"""

import gzip
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings, strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from equity_scorer import (  # noqa: E402
    GLOBAL_PROPORTIONS,
    compute_geographic_spread,
    compute_heim_score,
    compute_heterozygosity,
    compute_pairwise_fst,
    compute_representation_index,
)

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "equity_scorer.py"
PROJ = Path(__file__).resolve().parents[3]


def _matrix(pop1, pop2):
    """Genotype matrix (samples x variants) for two populations of equal size."""
    geno = np.array(pop1 + pop2, dtype=int)
    idx = {"P1": list(range(len(pop1))), "P2": list(range(len(pop1), len(geno)))}
    return geno, idx


# ---------------------------------------------------------------------------
# Nei's GST, by hand
# ---------------------------------------------------------------------------


def test_fst_is_one_for_alternately_fixed_populations():
    """Two populations fixed for opposite alleles have GST = 1.

    Nei 1973 (PNAS 70:3321): GST = (HT - HS) / HT. With p1 = 0 and p2 = 1 and
    equal sample sizes, the pooled frequency is 0.5, so HT = 2(0.5)(0.5) = 0.5
    and HS = 0, giving GST = (0.5 - 0) / 0.5 = 1.
    """
    geno, idx = _matrix([[0], [0], [0]], [[2], [2], [2]])
    _, fst = compute_pairwise_fst(geno, idx)
    assert fst[("P1", "P2")] == pytest.approx(1.0, abs=1e-9)


def test_fst_is_zero_for_identically_distributed_populations():
    """Same allele frequency in both populations gives HS = HT, so GST = 0."""
    geno, idx = _matrix([[1], [1], [1]], [[1], [1], [1]])
    _, fst = compute_pairwise_fst(geno, idx)
    assert fst[("P1", "P2")] == pytest.approx(0.0, abs=1e-9)


def test_fst_hand_worked_example():
    """p1 = 0.25, p2 = 0.75, equal n: GST = (0.5 - 0.375) / 0.5 = 0.25.

    Nei 1973. Four samples a side: P1 has one het and three hom ref
    (1/8 = 0.125 alt)... so instead take two hets and two hom ref in P1
    (p1 = 2/8 = 0.25) and two hets and two hom alt in P2 (p2 = 6/8 = 0.75).
    Pooled p = 0.5, HT = 0.5; HS = (2(0.25)(0.75) + 2(0.75)(0.25)) / 2 = 0.375;
    GST = 0.125 / 0.5 = 0.25.
    """
    geno, idx = _matrix(
        [[1], [1], [0], [0]],
        [[1], [1], [2], [2]],
    )
    _, fst = compute_pairwise_fst(geno, idx)
    assert fst[("P1", "P2")] == pytest.approx(0.25, abs=1e-9)


def test_heterozygosity_matches_the_definition_by_hand():
    """Four samples, genotypes 1,1,0,2: observed Het = 2/4, expected 2pq = 0.5.

    p = (1 + 1 + 0 + 2) / 8 = 0.5, so 2pq = 0.5 and the observed fraction of
    heterozygous calls is 2/4 = 0.5. The two agree only because this sample is
    exactly at Hardy-Weinberg proportions; the test pins both numbers so a
    change that swaps one for the other is caught.
    """
    geno = np.array([[1], [1], [0], [2]], dtype=int)
    obs, exp, _, _ = compute_heterozygosity(geno, {"P": [0, 1, 2, 3]})
    assert obs["P"] == pytest.approx(0.5)
    assert exp["P"] == pytest.approx(0.5)


def test_missing_calls_are_excluded_not_counted_as_reference():
    """A -1 call must drop out of both numerator and denominator.

    Three samples, one missing: genotypes 1, 0, -1 give observed Het 1/2 over
    the two called samples, not 1/3. p = 1/4, so 2pq = 2(0.25)(0.75) = 0.375.
    """
    geno = np.array([[1], [0], [-1]], dtype=int)
    obs, exp, _, _ = compute_heterozygosity(geno, {"P": [0, 1, 2]})
    assert obs["P"] == pytest.approx(0.5)
    assert exp["P"] == pytest.approx(0.375)


# ---------------------------------------------------------------------------
# HEIM components, by hand from the formula in SKILL.md
# ---------------------------------------------------------------------------


def test_representation_index_of_an_all_european_cohort():
    """RI = 1 - max deviation. A 100% EUR cohort deviates by 1 - 0.16 = 0.84.

    SKILL.md defines Representation_Index = 1 - max_deviation_from_global
    _proportions, and GLOBAL_PROPORTIONS puts EUR at 0.16, so RI = 0.16.
    """
    result = compute_representation_index({"EUR": 100})
    assert result["representation_index"] == pytest.approx(1 - (1 - GLOBAL_PROPORTIONS["EUR"]))


def test_geographic_spread_counts_continents_not_populations():
    """Five of the seven continental groups gives 5/7 = 0.714.

    Two labels from one continent must not count twice, and a label that is not
    a reference population must not count at all.
    """
    assert compute_geographic_spread({"AFR", "EUR", "EAS", "SAS", "AMR"}) == pytest.approx(5 / 7)
    assert compute_geographic_spread({"AFR", "AFR"}) == pytest.approx(1 / 7)
    assert compute_geographic_spread({"BRITISH", "YORUBA"}) == pytest.approx(0.0)


def test_heim_score_composite_by_hand():
    """A cohort matching the global proportions, with every component known.

    pop_counts in the global proportions gives RI = 1.0 (deviation 0).
    het 0.25 everywhere gives HB = 0.25 / 0.5 = 0.5. All 21 pairs of seven
    populations computed gives FC = 1.0, and all seven continents give
    GS = 1.0. With the default weights 0.35/0.25/0.20/0.20 the score is
    (0.35 x 1.0 + 0.25 x 0.5 + 0.20 x 1.0 + 0.20 x 1.0) x 100 = 87.5, which is
    'Excellent' on the SKILL.md band table (80-100).
    """
    counts = {k: int(round(v * 10000)) for k, v in GLOBAL_PROPORTIONS.items()}
    het = {k: 0.25 for k in GLOBAL_PROPORTIONS}
    result = compute_heim_score(counts, het, n_pairwise_fst=21)
    assert result["heim_score"] == pytest.approx(87.5, abs=0.6)
    assert result["rating"] == "Excellent"


@pytest.mark.parametrize(
    "n_continents, expected_score, expected_rating",
    [
        (7, 100.0, "Excellent"),   # 7/7 x 100
        (6, 85.7, "Excellent"),    # 6/7 x 100 = 85.71
        (5, 71.4, "Good"),         # 5/7 x 100 = 71.43
        (3, 42.9, "Fair"),         # 3/7 x 100 = 42.86
        (2, 28.6, "Poor"),         # 2/7 x 100 = 28.57
        (1, 14.3, "Critical"),     # 1/7 x 100 = 14.29
    ],
)
def test_heim_rating_bands_match_the_documented_table(
    n_continents, expected_score, expected_rating
):
    """The bands in SKILL.md are 80-100 Excellent, 60-79 Good, 40-59 Fair,
    20-39 Poor, 0-19 Critical.

    Weights (0, 0, 0, 1) make the score the geographic spread alone, which is
    `continents / 7` by the formula in SKILL.md, so each expected score is
    hand-computable and every band is covered.
    """
    counts = {k: 10 for k in list(GLOBAL_PROPORTIONS)[:n_continents]}
    het = {k: 0.25 for k in counts}
    n_pairs = n_continents * (n_continents - 1) // 2
    result = compute_heim_score(counts, het, n_pairs, weights=(0, 0, 0, 1))
    assert result["heim_score"] == pytest.approx(expected_score, abs=0.1)
    assert result["rating"] == expected_rating


# ---------------------------------------------------------------------------
# Input formats the skill promises
# ---------------------------------------------------------------------------


def test_gzipped_vcf_is_accepted(tmp_path):
    """SKILL.md promises `.vcf or .vcf.gz`, and AGENTS.md points this skill at
    `corpas-30x/subsets/chr20_snps_indels.vcf.gz`.

    The CLI routed on `Path.suffix`, which is `.gz` for a bgzipped VCF, so the
    documented input was refused with "unsupported file type '.gz'". The shared
    parser (`clawbio.common.parsers.open_genetic_file`) has handled gzip all
    along.
    """
    body = (
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tAFR_1\tAFR_2\tEUR_1\tEUR_2\n"
    )
    for p in range(100, 110):
        body += f"22\t{p}\trs{p}\tT\tA\t.\tPASS\t.\tGT\t0/1\t0/0\t1/1\t0/1\n"
    gz = tmp_path / "cohort.vcf.gz"
    with gzip.open(gz, "wt") as fh:
        fh.write(body)

    out = tmp_path / "out"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--input", str(gz), "--output", str(out)],
        capture_output=True, text=True, cwd=str(PROJ),
    )
    assert done.returncode == 0, done.stderr
    assert "unsupported file type" not in done.stderr
    assert (out / "report.md").is_file()


def test_tab_separated_ancestry_file_is_read_or_refused_cleanly(tmp_path):
    """`main()` routes `.tsv` to the CSV pipeline, so a TSV must parse as a TSV.

    A tab-separated file read with the default comma separator collapses to one
    column, and the run died with an uncaught
    `ValueError: No population/ancestry column found. Columns:
    ['sample_id\\tpopulation']` — a traceback, not a usable message.
    """
    tsv = tmp_path / "cohort.tsv"
    tsv.write_text(
        "sample_id\tpopulation\n"
        + "".join(f"S{i}\t{'EUR' if i % 2 else 'AFR'}\n" for i in range(10))
    )
    out = tmp_path / "out"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--input", str(tsv), "--output", str(out)],
        capture_output=True, text=True, cwd=str(PROJ),
    )
    assert "Traceback" not in done.stderr
    assert done.returncode == 0, done.stderr
    assert (out / "report.md").is_file()


def test_unsupported_suffix_is_refused_with_a_message(tmp_path):
    """A .txt input is refused with exit 1 and a message naming the formats."""
    bad = tmp_path / "cohort.txt"
    bad.write_text("sample_id,population\nS1,EUR\n")
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--input", str(bad), "--output", str(tmp_path / "o")],
        capture_output=True, text=True, cwd=str(PROJ),
    )
    assert done.returncode == 1
    assert "unsupported file type" in done.stderr.lower()
    assert "Traceback" not in done.stderr


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------


@settings(deadline=None, max_examples=40)
@given(
    counts=st.lists(st.integers(min_value=1, max_value=500), min_size=2, max_size=7),
    het=st.floats(min_value=0.0, max_value=0.5),
)
def test_heim_score_does_not_depend_on_population_order(counts, het):
    """The same cohort written in a different order must score the same.

    Both the score and the rating are read straight into a report, so an
    order-dependent score would make two reports of one cohort disagree.
    """
    pops = list(GLOBAL_PROPORTIONS)[: len(counts)]
    forward = dict(zip(pops, counts))
    backward = dict(reversed(list(forward.items())))
    het_values = {p: het for p in pops}
    a = compute_heim_score(forward, dict(het_values), len(pops) * (len(pops) - 1) // 2)
    b = compute_heim_score(backward, dict(het_values), len(pops) * (len(pops) - 1) // 2)
    assert a["heim_score"] == b["heim_score"]
    assert a["rating"] == b["rating"]
    assert 0.0 <= a["heim_score"] <= 100.0
