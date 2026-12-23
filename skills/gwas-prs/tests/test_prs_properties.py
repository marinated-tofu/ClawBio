"""Property-based tests for the gwas-prs scoring core.

AGENTS.md asks for a Hypothesis property on anything that computes or
converts, and names the ones that matter here: NaN or empty input never
producing a confident result, evidence for one allele never being read from
another, output not depending on input order, and more evidence in one
direction never moving the result the other way.

The same core is mirrored and proved in formal/lean/ClawBio/Prs/, and
tests/formal/test_prs_conformance.py replays every input in that model
through this code. These properties cover what the model's finite space
cannot reach: arbitrary weights, arbitrary genotype strings, whole files
through the parser, and the percentile estimator, whose `erf` has no exact
integer counterpart.

Seven defects were found here by stating the rule first and then running the
code; each was recorded as a strict xfail, and each is now fixed. The tests
below are those same tests with the marker removed, so a regression goes red
rather than quiet. The old behaviour is named in each docstring.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest
from hypothesis import HealthCheck, assume, example, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))
sys.path.insert(0, str(SKILL_DIR.parent.parent))

import gwas_prs  # noqa: E402

from clawbio.common.parsers import genotypes_to_simple, parse_vcf  # noqa: E402

BASES = "ACGT"

# Genotype spellings a real DTC or VCF file produces, in the shapes the
# parsers hand on: homozygous and heterozygous base pairs, hemizygous single
# bases, lowercase, the 23andMe indel and no-call spellings, phased VCF output
# (already joined to bases by parse_vcf), and the multi-character strings
# parse_vcf builds for indel and polyploid calls.
DIPLOID_SPELLINGS = [a + b for a in BASES for b in BASES]
REAL_SPELLINGS = (
    DIPLOID_SPELLINGS
    + list(BASES)
    + ["ag", "aG", "Ag"]
    + ["--", "-", "", "00", "II", "DD", "ID", "I", "D"]
    + ["ATAT", "AAT", "ATA", "GGG", "AAA", "ATT", "AT", "TA"]
)

genotype_st = st.sampled_from(REAL_SPELLINGS)
base_st = st.sampled_from(BASES)
allele_st = st.sampled_from(list(BASES) + ["AT", "ATT", "AAT", "TA"])
weight_st = st.floats(min_value=-5.0, max_value=5.0, allow_nan=False, allow_infinity=False)


def make_variants(weights, effect_allele="A", other_allele="G", freqs=None):
    out = []
    for i, w in enumerate(weights):
        v = {"rsid": f"rs{i}", "effect_allele": effect_allele, "effect_weight": w}
        if other_allele is not None:
            v["other_allele"] = other_allele
        if freqs is not None:
            v["allele_freq"] = freqs[i]
        out.append(v)
    return out


def write_scoring_file(path, rows, header=None):
    """Write a minimal PGS-shaped scoring file. `rows` are already TSV."""
    head = header or "rsID\teffect_allele\tother_allele\teffect_weight\tallelefrequency_effect"
    path.write_text("#pgs_id=TEST\n" + head + "\n" + "".join(r + "\n" for r in rows))
    return path


# --------------------------------------------------------------------------
# 1. Dosage
# --------------------------------------------------------------------------


@given(genotype=genotype_st, effect=allele_st, other=allele_st)
def test_a_dosage_is_zero_one_two_or_not_a_call(genotype, effect, other):
    """FIXED FINDING 1. A dosage is 0, 1, 2, or None -- never 3.

    `compute_allele_dosage` used to loop over the genotype string's characters
    with nothing bounding the count, so `parse_vcf`'s spelling of a complete
    polyploid call, `GGG`, scored 3. It now decodes the genotype as one or two
    whole alleles, and answers None when it cannot.
    """
    assert gwas_prs.compute_allele_dosage(genotype, effect, other) in (0, 1, 2, None)


def test_dosage_never_exceeds_two_through_the_real_vcf_parser(tmp_path):
    """The same property end to end, from a VCF row through the real parser."""
    vcf = tmp_path / "polyploid.vcf"
    vcf.write_text(
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
        "1\t100\trs800\tA\tG\t.\t.\t.\tGT\t1/1/1\n"
    )
    genotypes = genotypes_to_simple(parse_vcf(vcf))
    assert genotypes["rs800"] == "GGG"  # three called alleles, joined
    dosage, reason = gwas_prs.decode_dosage(genotypes["rs800"], "G", "A")
    assert dosage is None
    assert reason == gwas_prs.DOSAGE_REASON_NOT_A_CALL


def test_indel_reference_copies_are_not_counted_as_effect_alleles(tmp_path):
    """FIXED FINDING 3. An indel's reference copies are not effect alleles.

    At `REF=AT ALT=A` -- a one-base deletion written with the anchor base --
    `parse_vcf` spells a hom-reference call `ATAT`. Counting characters
    matched the `A` of each reference copy and returned dosage 2 for someone
    carrying no copy of the effect allele; a het call `AAT` also returned 2.
    Decoding whole alleles gives 0 and 1.
    """
    vcf = tmp_path / "indel.vcf"
    vcf.write_text(
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
        "1\t200\trs900\tAT\tA\t.\t.\t.\tGT\t0/0\n"
        "1\t300\trs901\tAT\tA\t.\t.\t.\tGT\t0/1\n"
        "1\t400\trs902\tAT\tA\t.\t.\t.\tGT\t1/1\n"
    )
    genotypes = genotypes_to_simple(parse_vcf(vcf))
    assert genotypes["rs900"] == "ATAT"  # the hom-reference call, as spelled
    # Effect allele "A" is the deletion; "AT" is the reference.
    assert gwas_prs.compute_allele_dosage(genotypes["rs900"], "A", "AT") == 0
    assert gwas_prs.compute_allele_dosage(genotypes["rs901"], "A", "AT") == 1
    assert gwas_prs.compute_allele_dosage(genotypes["rs902"], "A", "AT") == 2


@given(
    first=st.booleans(),
    second=st.booleans(),
    effect=allele_st,
    other=allele_st,
)
def test_flipping_the_effect_allele_complements_the_dosage(first, second, effect, other):
    """Flipping which allele is the effect allele gives `2 - dosage`.

    Genotypes are built from the variant's own two alleles rather than
    filtered down to them, so the property is exercised on every combination
    including the indel spellings.
    """
    assume(effect != other)
    genotype = (effect if first else other) + (effect if second else other)
    forward = gwas_prs.compute_allele_dosage(genotype, effect, other)
    flipped = gwas_prs.compute_allele_dosage(genotype, other, effect)
    assume(forward is not None and flipped is not None)  # not ambiguous
    assert flipped == 2 - forward


@given(genotype=genotype_st, effect=base_st, other=base_st)
def test_a_scored_diploid_genotype_accounts_for_both_copies(genotype, effect, other):
    """FIXED FINDING 2 (the detectable signature).

    For a genotype that is a real diploid call in the variant's alleles, the
    two orientations sum to exactly 2. A genotype carrying anything else --
    a no-call, a third allele, the opposite strand -- used to score dosage 0
    on both orientations and be counted as coverage anyway; now neither
    orientation scores it at all.
    """
    assume(effect != other)
    forward = gwas_prs.compute_allele_dosage(genotype, effect, other)
    flipped = gwas_prs.compute_allele_dosage(genotype, other, effect)
    if forward is None or flipped is None:
        assert forward is None and flipped is None
    elif len(genotype) == len(effect) + len(other) or forward + flipped == 2:
        assert forward + flipped == 2
    else:  # hemizygous: one copy, so one orientation holds it
        assert forward + flipped == 1


@given(genotype=genotype_st, effect=base_st, other=base_st)
def test_dosage_is_case_insensitive(genotype, effect, other):
    """A lowercase genotype or allele scores the same as uppercase."""
    assert gwas_prs.compute_allele_dosage(
        genotype.lower(), effect.lower(), other.lower()
    ) == gwas_prs.compute_allele_dosage(
        genotype.upper(), effect.upper(), other.upper()
    )


COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}
ALLELE_PAIRS = [(a, b) for a in BASES for b in BASES if a != b]


@given(
    first=st.booleans(),
    second=st.booleans(),
    pair=st.sampled_from(ALLELE_PAIRS),
)
def test_a_strand_flipped_genotype_is_never_scored(first, second, pair):
    """A genotype on the opposite strand is refused, not flipped silently.

    Guessing the strand would invert that variant's contribution without
    saying so. At a palindromic site (A/T or C/G) the complement of the pair
    *is* the pair, so a strand flip is indistinguishable from a real call
    there and this skill, like every other, cannot detect it -- which is why
    the genotype file's build and strand are the caller's responsibility.
    """
    effect, other = pair
    genotype = COMPLEMENT[effect if first else other] + COMPLEMENT[
        effect if second else other
    ]
    dosage, reason = gwas_prs.decode_dosage(genotype, effect, other)
    palindromic = {COMPLEMENT[effect], COMPLEMENT[other]} == {effect, other}
    if palindromic:
        assert dosage in (0, 1, 2)  # undetectable, documented limitation
    else:
        assert dosage is None
        assert reason == gwas_prs.DOSAGE_REASON_NOT_A_CALL


# --------------------------------------------------------------------------
# 2. The weighted sum
# --------------------------------------------------------------------------


@given(
    weights=st.lists(weight_st, min_size=1, max_size=20),
    genotypes=st.lists(genotype_st, min_size=1, max_size=20),
)
@settings(deadline=None)
def test_score_is_the_sum_of_its_contributions(weights, genotypes):
    """`raw_score` is exactly the sum of the per-variant contributions, and
    every variant is scored, missing or unscorable -- never two of them and
    never none."""
    n = min(len(weights), len(genotypes))
    variants = make_variants(weights[:n])
    genotype_dict = {f"rs{i}": genotypes[i] for i in range(n)}
    out = gwas_prs.calculate_prs(genotype_dict, variants)
    assert out["raw_score"] == pytest.approx(
        sum(v["contribution"] for v in out["per_variant"]), abs=1e-9
    )
    assert (
        out["variants_used"] + out["variants_missing"] + out["variants_unscorable"]
        == out["variants_total"]
    )
    statuses = [v["status"] for v in out["per_variant"]]
    assert statuses.count("scored") == out["variants_used"]
    assert statuses.count("missing") == out["variants_missing"]
    assert statuses.count("unscorable") == out["variants_unscorable"]


@given(
    weights=st.lists(weight_st, min_size=1, max_size=20),
    genotypes=st.lists(genotype_st, min_size=1, max_size=20),
)
@settings(deadline=None)
def test_only_scored_variants_count_as_coverage(weights, genotypes):
    """FIXED FINDING 2. `overlap_fraction` counts scorable variants only.

    A variant whose genotype could not be read used to take the same branch
    as a real reference homozygote: dosage 0, `status` "scored", counted in
    `variants_used` and in `overlap_fraction`, so the `--min-overlap` gate was
    computed from a coverage figure that included variants nothing could be
    read from.
    """
    n = min(len(weights), len(genotypes))
    variants = make_variants(weights[:n])
    genotype_dict = {f"rs{i}": genotypes[i] for i in range(n)}
    out = gwas_prs.calculate_prs(genotype_dict, variants)
    assert out["overlap_fraction"] == pytest.approx(
        out["variants_used"] / out["variants_total"]
    )
    for v in out["per_variant"]:
        if v["status"] == "scored":
            assert v["dosage"] in (0, 1, 2)
            assert set(v["genotype"].upper()) <= set("AG")  # the variant's alleles
            assert v["reason"] is None
        else:
            assert v["dosage"] is None
            assert v["contribution"] == 0.0
    assert len(out["scored_variants"]) == out["variants_used"]


@given(
    weights=st.lists(weight_st, min_size=2, max_size=30),
    genotypes=st.lists(genotype_st, min_size=2, max_size=30),
    perm=st.randoms(use_true_random=False),
)
@settings(deadline=None, suppress_health_check=[HealthCheck.too_slow])
def test_score_does_not_depend_on_variant_order(weights, genotypes, perm):
    """Reordering the scoring file does not change the score.

    Proved exactly over integer weights in formal/lean/ClawBio/Prs/Rules.lean
    (`scoreOrderIndependent`, for every permutation of every list). Over
    float it holds only to within rounding, so the tolerance here is relative
    to the magnitude of the terms summed.
    """
    n = min(len(weights), len(genotypes))
    variants = make_variants(weights[:n])
    genotype_dict = {f"rs{i}": genotypes[i] for i in range(n)}
    shuffled = list(variants)
    perm.shuffle(shuffled)
    a = gwas_prs.calculate_prs(genotype_dict, variants)["raw_score"]
    b = gwas_prs.calculate_prs(genotype_dict, shuffled)["raw_score"]
    magnitude = sum(abs(w) for w in weights[:n]) * 2
    assert a == pytest.approx(b, abs=1e-12 * max(magnitude, 1.0))


@given(weights=st.lists(weight_st, min_size=1, max_size=10))
@settings(deadline=None)
def test_a_missing_rsid_contributes_nothing(weights):
    """A variant the genotype file does not carry adds nothing and is counted
    as missing rather than as a reference homozygote."""
    variants = make_variants(weights)
    out = gwas_prs.calculate_prs({}, variants)
    assert out["raw_score"] == 0.0
    assert out["variants_used"] == 0
    assert out["variants_missing"] == len(weights)
    assert out["overlap_fraction"] == 0.0
    assert all(v["dosage"] is None for v in out["per_variant"])


@given(weights=st.lists(weight_st, min_size=1, max_size=10))
@settings(deadline=None)
def test_more_effect_alleles_never_lower_a_positive_score(weights):
    """More copies of a positively weighted allele never lower the score.

    AGENTS.md's "more evidence in one direction never moves the result the
    other way", for the scoring layer.
    """
    n = len(weights)
    variants = make_variants([abs(w) for w in weights])
    low = {f"rs{i}": "GG" for i in range(n)}
    mid = {f"rs{i}": "AG" for i in range(n)}
    high = {f"rs{i}": "AA" for i in range(n)}
    scores = [
        gwas_prs.calculate_prs(g, variants)["raw_score"] for g in (low, mid, high)
    ]
    assert scores[0] <= scores[1] + 1e-12 <= scores[2] + 2e-12


# --------------------------------------------------------------------------
# 3. The scoring file: no confident score from a value that carries none
# --------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["NaN", "nan", "inf", "-inf", "Infinity"])
def test_a_non_finite_weight_is_refused_with_the_row_named(tmp_path, bad):
    """FIXED FINDING 4. A NaN weight no longer produces a confident "High".

    `float()` accepts "NaN" and "inf", so the value used to enter the sum.
    `raw_score` became nan, the percentile became nan, and
    `_assign_risk_category`'s `percentile <= threshold` chain was False for
    every band, so it fell through to its final "High": a report stating High
    risk beside a nan percentile.
    """
    path = write_scoring_file(
        tmp_path / "bad_weight.txt",
        [f"rs1\tA\tG\t{bad}\t0.3", "rs2\tA\tG\t0.1\t0.3", "rs3\tA\tG\t0.2\t0.3"],
    )
    with pytest.raises(gwas_prs.ScoringFileError) as exc:
        gwas_prs.parse_scoring_file(path)
    message = str(exc.value)
    assert "line 3" in message  # the row, 1-based in the file
    assert "effect_weight" in message
    assert "rs1" in message


@pytest.mark.parametrize("bad", ["-0.1", "1.5", "nan", "inf", "100"])
def test_an_impossible_allele_frequency_is_refused(tmp_path, bad):
    """A frequency outside 0 to 1 is not a frequency.

    It would give a negative variance in the Hardy-Weinberg null, and
    `math.sqrt` of that raises, so the run would end in a traceback instead of
    a named row.
    """
    path = write_scoring_file(
        tmp_path / "bad_freq.txt",
        ["rs1\tA\tG\t0.1\t0.3", f"rs2\tA\tG\t0.1\t{bad}"],
    )
    with pytest.raises(gwas_prs.ScoringFileError) as exc:
        gwas_prs.parse_scoring_file(path)
    assert "line 4" in str(exc.value)
    assert "allelefrequency_effect" in str(exc.value)


@pytest.mark.parametrize(
    "row,column",
    [
        ("rs2\t\tG\t0.1\t0.3", "effect_allele"),
        ("rs2\t-\tG\t0.1\t0.3", "effect_allele"),
        ("rs2\tN\tG\t0.1\t0.3", "effect_allele"),
        ("rs2\tA\tI\t0.1\t0.3", "other_allele"),
    ],
)
def test_an_allele_that_is_not_acgt_is_refused(tmp_path, row, column):
    """Found on the second pass over the fix, not by the first round.

    A harmonised scoring file spells alleles in ACGT, indels included. An
    empty effect allele silently matched nothing and took every variant of the
    panel out of coverage with no reason given, and a deletion spelled `-`
    collides with the no-call spelling DTC files use: `decode_dosage('--',
    '-', 'A')` read a no-call as two copies of the deletion.
    """
    path = write_scoring_file(tmp_path / "bad_allele.txt", ["rs1\tA\tG\t0.1\t0.3", row])
    with pytest.raises(gwas_prs.ScoringFileError) as exc:
        gwas_prs.parse_scoring_file(path)
    assert column in str(exc.value)
    assert "line 4" in str(exc.value)


def test_the_same_allele_as_both_effect_and_other_is_refused(tmp_path):
    """Also from the second pass. With `effect_allele == other_allele` the
    genotype `AA` decodes as two copies of the effect allele, so every
    reference homozygote would get that variant's full weight."""
    path = write_scoring_file(tmp_path / "same.txt", ["rs1\tA\tA\t0.1\t0.3"])
    with pytest.raises(gwas_prs.ScoringFileError) as exc:
        gwas_prs.parse_scoring_file(path)
    assert "both effect_allele and other_allele" in str(exc.value)


def test_a_repeated_variant_is_refused(tmp_path):
    """Also from the second pass. The same rsID with the same effect allele
    twice added its contribution to the score twice: two identical rows of
    weight 1.0 against a homozygous genotype scored 4.0, not 2.0. A
    multi-allelic site, which has one row per ALT allele, is still accepted."""
    path = write_scoring_file(
        tmp_path / "dup.txt", ["rs1\tA\tG\t1.0\t0.3", "rs1\tA\tG\t1.0\t0.3"]
    )
    with pytest.raises(gwas_prs.ScoringFileError) as exc:
        gwas_prs.parse_scoring_file(path)
    assert "more than once" in str(exc.value)

    multi = write_scoring_file(
        tmp_path / "multi.txt", ["rs1\tA\tG\t1.0\t0.3", "rs1\tC\tG\t1.0\t0.3"]
    )
    assert len(gwas_prs.parse_scoring_file(multi)) == 2


def test_a_blank_frequency_is_not_an_error(tmp_path):
    """Real harmonised files leave the frequency column empty. That is not a
    malformed value, it is an absent one."""
    path = write_scoring_file(
        tmp_path / "blank_freq.txt",
        ["rs1\tA\tG\t0.1\t", "rs2\tA\tG\t0.1\tNA"],
    )
    variants = gwas_prs.parse_scoring_file(path)
    assert len(variants) == 2
    assert all("allele_freq" not in v for v in variants)


@given(
    weight=st.floats(allow_nan=True, allow_infinity=True),
    freq=st.floats(allow_nan=True, allow_infinity=True),
)
@settings(deadline=None, max_examples=50)
def test_a_scoring_file_either_parses_cleanly_or_is_refused(tmp_path_factory, weight, freq):
    """Whatever the two numeric columns hold, the parser answers with usable
    variants or raises ScoringFileError. Never a NaN in the output, never a
    traceback from somewhere else."""
    path = write_scoring_file(
        tmp_path_factory.mktemp("sf") / "s.txt",
        [f"rs1\tA\tG\t{weight!r}\t{freq!r}"],
    )
    try:
        variants = gwas_prs.parse_scoring_file(path)
    except gwas_prs.ScoringFileError:
        return
    for v in variants:
        assert math.isfinite(v["effect_weight"])
        assert 0.0 <= v.get("allele_freq", 0.5) <= 1.0


# --------------------------------------------------------------------------
# 4. Percentiles and risk bands
# --------------------------------------------------------------------------


@given(percentile=st.floats(min_value=0.0, max_value=100.0))
def test_risk_band_is_monotone_in_the_percentile(percentile):
    """A higher percentile never lands in a lower risk band."""
    order = {"Low": 0, "Average": 1, "Elevated": 2, "High": 3}
    here = order[gwas_prs._assign_risk_category(percentile)]
    higher = order[gwas_prs._assign_risk_category(min(percentile + 1.0, 100.0))]
    assert higher >= here


def test_a_percentile_on_a_cutoff_lands_on_the_lower_band():
    """`percentile <= threshold`, so each cutoff belongs to the band below."""
    assert gwas_prs._assign_risk_category(25.0) == "Low"
    assert gwas_prs._assign_risk_category(25.1) == "Average"
    assert gwas_prs._assign_risk_category(75.0) == "Average"
    assert gwas_prs._assign_risk_category(95.0) == "Elevated"
    assert gwas_prs._assign_risk_category(95.1) == "High"


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_a_non_finite_percentile_gets_no_band(bad):
    """`nan <= threshold` is False for every band, so the loop used to fall
    through to "High"."""
    assert gwas_prs._assign_risk_category(bad) is None


@given(z=st.floats(min_value=-8.0, max_value=8.0))
def test_percentile_from_z_is_a_cdf(z):
    """`_percentile_from_z` is a distribution function: inside 0..100,
    increasing, and symmetric about 50."""
    p = gwas_prs._percentile_from_z(z)
    assert 0.0 <= p <= 100.0
    assert gwas_prs._percentile_from_z(z + 0.1) >= p
    assert p + gwas_prs._percentile_from_z(-z) == pytest.approx(100.0, abs=1e-9)


@given(
    raw=st.floats(min_value=-20.0, max_value=20.0),
    n=st.integers(min_value=0, max_value=12),
)
@settings(deadline=None)
def test_the_band_follows_the_percentile_the_report_prints(raw, n):
    """FIXED FINDING 7. The band is read off the percentile that is printed.

    `estimate_percentile` reported `round(pct, 1)` and passed the *unrounded*
    `pct` to `_assign_risk_category`, so 94.96 and 95.04 both printed "95.0"
    with the bands "Elevated" and "High".
    """
    variants = make_variants([0.1] * n, freqs=[0.3] * n)
    genotypes = {f"rs{i}": "AA" for i in range(n)}
    prs = gwas_prs.calculate_prs(genotypes, variants)
    out = gwas_prs.estimate_percentile(raw, "NOT_A_CURATED_PANEL", variants, prs)
    if out["percentile"] is None:
        assert out["risk_category"] is None
        assert out["reason"] in gwas_prs.PCT_REASON_TEXT
    else:
        assert out["risk_category"] == gwas_prs._assign_risk_category(
            out["percentile"]
        )
        assert out["percentile"] == round(out["percentile"], 1)


def _z_for_percentile(target: float) -> float:
    """The z-score whose percentile is `target`, by bisection on the CDF."""
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if gwas_prs._percentile_from_z(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@pytest.mark.parametrize(
    "target,printed,band",
    [
        (24.96, 25.0, "Low"),
        (25.04, 25.0, "Low"),
        (94.96, 95.0, "Elevated"),
        (95.04, 95.0, "Elevated"),
        (74.96, 75.0, "Average"),
        (75.04, 75.0, "Average"),
    ],
)
def test_a_percentile_either_side_of_a_cutoff_prints_one_band(target, printed, band):
    """FIXED FINDING 7, with the witness constructed rather than searched for.

    A percentile within 0.05 of a cutoff is the only place the defect showed,
    and a random score lands there about once in a thousand draws, so the
    property above can pass while the bug is present. This builds the raw
    score that produces the percentile exactly: 94.96 and 95.04 both print
    "95.0", and both must print the band of 95.0, which is "Elevated".
    """
    panel_id = "CLAWBIO-T2D-8"
    ref = gwas_prs.CURATED_SCORES[panel_id]["reference_distribution"]
    raw = ref["mean"] + _z_for_percentile(target) * ref["sd"]
    variants = make_variants([0.1] * 8, freqs=[0.3] * 8)
    prs = gwas_prs.calculate_prs({f"rs{i}": "AA" for i in range(8)}, variants)
    out = gwas_prs.estimate_percentile(raw, panel_id, variants, prs)
    assert out["method"] == "curated_reference"
    assert out["percentile"] == printed
    assert out["risk_category"] == band


@given(
    raw=st.floats(min_value=-20.0, max_value=20.0),
    weights=st.lists(weight_st, min_size=3, max_size=12),
)
@settings(deadline=None)
def test_a_reported_percentile_is_a_real_percentile(raw, weights):
    """Whatever tier answers, a reported percentile lies in 0..100 and comes
    with a band and a variant count, or there is no percentile and a reason."""
    freqs = [0.3] * len(weights)
    variants = make_variants(weights, freqs=freqs)
    genotypes = {f"rs{i}": "AA" for i in range(len(weights))}
    prs = gwas_prs.calculate_prs(genotypes, variants)
    out = gwas_prs.estimate_percentile(raw, "NOT_A_CURATED_PANEL", variants, prs)
    if out["percentile"] is None:
        assert out["risk_category"] is None
        assert out["reason"] in gwas_prs.PCT_REASON_TEXT
    else:
        assert 0.0 <= out["percentile"] <= 100.0
        assert out["risk_category"] in {"Low", "Average", "Elevated", "High"}
        assert out["variants_in_distribution"] == prs["variants_used"]


@given(
    n_total=st.integers(min_value=3, max_value=40),
    n_with_freq=st.integers(min_value=0, max_value=40),
)
@settings(deadline=None)
def test_percentile_is_not_estimated_from_a_fraction_of_the_panel(n_total, n_with_freq):
    """FIXED FINDING 5. The null distribution covers every scored variant.

    Tier 2 used to build its distribution from whichever rows carried a
    frequency -- as few as three -- and compare it with a score summed over
    the whole panel. With 3 of 77 frequencies present the z-score was 135.591
    and the percentile 100.0, "High", labelled `allele_frequency_estimate`
    with no sign that 74 variants were outside the distribution.
    """
    assume(n_with_freq <= n_total)
    variants = []
    for i in range(n_total):
        v = {"rsid": f"rs{i}", "effect_allele": "A", "other_allele": "G",
             "effect_weight": 0.1}
        if i < n_with_freq:
            v["allele_freq"] = 0.3
        variants.append(v)
    genotypes = {f"rs{i}": "AA" for i in range(n_total)}
    prs = gwas_prs.calculate_prs(genotypes, variants)
    out = gwas_prs.estimate_percentile(
        prs["raw_score"], "NOT_A_CURATED_PANEL", variants, prs
    )
    if n_with_freq == n_total:
        assert out["method"] == "allele_frequency_estimate"
        assert out["variants_in_distribution"] == n_total
    else:
        assert out["percentile"] is None
        assert out["reason"] in (
            gwas_prs.PCT_REASON_FREQ_COVERAGE,
            gwas_prs.PCT_REASON_NO_REFERENCE,
        )


@given(n_genotyped=st.integers(min_value=0, max_value=77))
@settings(deadline=None)
def test_percentile_conditions_on_the_variants_actually_genotyped(n_genotyped):
    """FIXED FINDING 6. The null covers the genotyped variants, not the panel.

    Tier 2's expected score summed `2*freq*weight` over every variant with a
    frequency, including the ones the genotype file did not carry, which
    contributed 0 to the score. Eight of 77 variants, every one homozygous for
    the effect allele -- the highest-risk genotype available -- came out at the
    0.0th percentile, "Low".
    """
    variants = make_variants([0.1] * 77, freqs=[0.3] * 77)
    genotypes = {f"rs{i}": "AA" for i in range(n_genotyped)}
    prs = gwas_prs.calculate_prs(genotypes, variants)
    out = gwas_prs.estimate_percentile(
        prs["raw_score"], "NOT_A_CURATED_PANEL", variants, prs
    )
    if n_genotyped < gwas_prs.MIN_VARIANTS_FOR_NORMAL_APPROX:
        assert out["percentile"] is None
        return
    # Every genotyped variant is homozygous for a positively weighted effect
    # allele, so the score is at the top of its own distribution however many
    # variants were read.
    assert out["variants_in_distribution"] == n_genotyped
    assert out["risk_category"] == "High", (n_genotyped, out)


def test_a_curated_reference_is_not_used_on_a_partial_panel():
    """FIXED FINDING 6, tier 1. The curated mean and SD describe the whole
    panel, so a partial score placed in it is biased downwards by the weight
    of whatever is missing."""
    panel_id = "CLAWBIO-T2D-8"
    variants = gwas_prs.parse_scoring_file(gwas_prs.curated_panel_path(panel_id))
    genotypes = {v["rsid"]: v["effect_allele"] * 2 for v in variants}
    full = gwas_prs.calculate_prs(genotypes, variants)
    assert full["variants_used"] == len(variants)
    assert gwas_prs.estimate_percentile(
        full["raw_score"], panel_id, variants, full
    )["method"] == "curated_reference"

    del genotypes[variants[0]["rsid"]]
    partial = gwas_prs.calculate_prs(genotypes, variants)
    out = gwas_prs.estimate_percentile(
        partial["raw_score"], panel_id, variants, partial
    )
    # The panel carries a frequency for every variant, so the fallback is the
    # Hardy-Weinberg null over exactly the seven variants that were scored.
    assert out["method"] == "allele_frequency_estimate"
    assert out["variants_in_distribution"] == len(variants) - 1
    assert "scored variants only" in out["reference_population"]


def test_a_percentile_without_coverage_information_is_refused():
    """A three-argument call cannot check that the score and the distribution
    cover the same variants, so it gets no percentile."""
    variants = make_variants([0.1] * 5, freqs=[0.3] * 5)
    out = gwas_prs.estimate_percentile(0.5, "NOT_A_CURATED_PANEL", variants)
    assert out["percentile"] is None
    assert out["risk_category"] is None
    assert out["reason"] == gwas_prs.PCT_REASON_PARTIAL_COVERAGE


@pytest.mark.parametrize("raw", [float("nan"), float("inf")])
def test_a_non_finite_score_gets_no_percentile(raw):
    variants = make_variants([0.1] * 5, freqs=[0.3] * 5)
    prs = gwas_prs.calculate_prs({f"rs{i}": "AA" for i in range(5)}, variants)
    out = gwas_prs.estimate_percentile(raw, "NOT_A_CURATED_PANEL", variants, prs)
    assert out["percentile"] is None
    assert out["reason"] == gwas_prs.PCT_REASON_NOT_FINITE


def test_empty_weights_do_not_produce_a_confident_score():
    """An empty scoring file produces no score and no percentile."""
    out = gwas_prs.calculate_prs({"rs0": "AA"}, [])
    assert out["raw_score"] == 0.0
    assert out["variants_total"] == 0
    assert out["overlap_fraction"] == 0.0
    pct = gwas_prs.estimate_percentile(0.0, "NOT_A_CURATED_PANEL", [], out)
    assert pct["method"] == "unavailable"
    assert pct["risk_category"] is None
    assert pct["reason"] == gwas_prs.PCT_REASON_NO_VARIANTS_SCORED


# --------------------------------------------------------------------------
# 5. Invariants the tables themselves have to keep
# --------------------------------------------------------------------------


def test_risk_category_thresholds_ascend_to_one_hundred():
    """`_assign_risk_category` returns the first label whose threshold the
    percentile does not exceed, so the map is only monotone if the thresholds
    ascend, and only total if the last one is 100. Both were implicit."""
    thresholds = [t for t, _ in gwas_prs.RISK_CATEGORIES]
    assert thresholds == sorted(thresholds)
    assert len(set(thresholds)) == len(thresholds)
    assert thresholds[-1] == 100
    assert [label for _, label in gwas_prs.RISK_CATEGORIES] == [
        "Low", "Average", "Elevated", "High"
    ]


def test_every_curated_reference_distribution_is_usable():
    """A reference distribution with a zero or negative SD gives no z-score,
    and `estimate_percentile` would fall through to "unavailable" for a panel
    the skill advertises a percentile for."""
    for panel_id, meta in gwas_prs.CURATED_SCORES.items():
        ref = meta["reference_distribution"]
        assert math.isfinite(ref["mean"]), panel_id
        assert ref["sd"] > 0, panel_id
        assert ref.get("population"), panel_id


def test_every_curated_panel_file_has_the_variant_count_it_claims():
    """`variants_count` in CURATED_SCORES is what the bundled file holds.

    The percentile tier now turns on whether every variant of the panel was
    scored, so a metadata count that disagreed with the file would mislead a
    reader about how much of the panel the percentile rests on.
    """
    for panel_id, meta in gwas_prs.CURATED_SCORES.items():
        variants = gwas_prs.parse_scoring_file(gwas_prs.curated_panel_path(panel_id))
        assert len(variants) == meta["variants_count"], panel_id
        assert len({v["rsid"] for v in variants}) == len(variants), panel_id


# --------------------------------------------------------------------------
# 6. End to end through the CLI
# --------------------------------------------------------------------------


def test_the_cli_refuses_a_scoring_file_with_a_nan_weight(tmp_path):
    """The house error path: exit 1, the row named, no traceback."""
    import subprocess

    genotype = tmp_path / "patient.txt"
    genotype.write_text(
        "# rsid\tchromosome\tposition\tgenotype\n"
        "rs1\t1\t100\tAA\nrs2\t1\t200\tAG\nrs3\t1\t300\tGG\n"
    )
    # A pre-downloaded scoring file at the Catalog cache path, so the run
    # needs no network. Not marked as a curated panel, or --pgs-id would
    # refuse it (issue #356).
    score_id = "PGS9999991"
    panel = gwas_prs.DATA_DIR / f"{score_id}_hmPOS_GRCh37.txt"
    panel.write_text(
        "#pgs_id=PGS9999991\n"
        "rsID\teffect_allele\tother_allele\teffect_weight\n"
        "rs1\tA\tG\t0.1\nrs2\tA\tG\tNaN\nrs3\tA\tG\t0.2\n"
    )
    try:
        proc = subprocess.run(
            [sys.executable, str(SKILL_DIR / "gwas_prs.py"),
             "--pgs-id", score_id, "--input", str(genotype),
             "--output", str(tmp_path / "out")],
            capture_output=True, text=True, timeout=120,
        )
    finally:
        panel.unlink(missing_ok=True)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "Traceback" not in proc.stderr
    assert "effect_weight" in proc.stdout
    assert "line 4" in proc.stdout


@pytest.mark.parametrize("bad", ["2", "-1", "50"])
def test_the_cli_refuses_a_min_overlap_that_is_not_a_fraction(tmp_path, bad):
    """Found on the second pass. `--min-overlap 2` withheld every score,
    including a fully covered one, and `--min-overlap -1` withheld none,
    both without saying anything."""
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "gwas_prs.py"), "--demo",
         "--min-overlap", bad, "--output", str(tmp_path / "out")],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "--min-overlap" in proc.stdout
    assert "Traceback" not in proc.stderr


def test_the_demo_writes_json_with_no_nan_and_a_reason_for_every_missing_band(tmp_path):
    """Every output file parses as strict JSON, and a score without a band
    says why."""
    import subprocess

    out = tmp_path / "demo"
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "gwas_prs.py"), "--demo",
         "--output", str(out)],
        capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    results = json.loads((out / "prs_results.json").read_text())
    assert results
    for r in results:
        assert math.isfinite(r["raw_score"])
        if r["percentile"] is None:
            assert r["risk_category"] is None
            assert r["percentile_reason"] in gwas_prs.PCT_REASON_TEXT
        else:
            assert r["risk_category"] == gwas_prs._assign_risk_category(
                r["percentile"]
            )
            assert r["variants_in_distribution"] == r["variants_used"]
        assert (
            r["variants_used"] + r["variants_unscorable"] <= r["variants_total"]
        )
    envelope = json.loads((out / "result.json").read_text())
    assert envelope["summary"]["scores_calculated"] == len(results)

    # A number in the report is the number in the JSON. The report is what a
    # reader sees and the JSON is what a downstream skill reads, and the two
    # disagreeing would be worse than either being wrong on its own.
    report = (out / "prs_report.md").read_text()
    for r in results:
        row = next(
            line for line in report.splitlines()
            if line.startswith(f"| {r['score_id']} |")
        )
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert cells[2] == f"{r['raw_score']:.4f}", (r["score_id"], row)
        if r["percentile"] is None:
            assert cells[3] == "not estimated"
            assert cells[4] == "not assigned"
        else:
            assert cells[3] == f"{r['percentile']:.1f}%"
            assert cells[4] == r["risk_category"]
        assert cells[5] == f"{r['overlap_fraction'] * 100:.1f}%"
