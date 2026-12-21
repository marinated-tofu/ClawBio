"""Property-based tests for the gwas-prs scoring core.

AGENTS.md asks for a Hypothesis property on anything that computes or
converts, and names the four that matter here: NaN or empty input never
producing a confident result, evidence for one allele never being read from
another, output not depending on input order, and more evidence in one
direction never moving the result the other way.

The same core is mirrored and proved in formal/lean/ClawBio/Prs/, and
tests/formal/test_prs_conformance.py replays every input in that model
through this code. These properties cover what the model's finite space
cannot reach: arbitrary weights, arbitrary genotype strings, and the
percentile estimator, whose `erf` has no exact integer counterpart.

The `xfail(strict=True)` tests at the end are defects, not wishes. Each was
found by stating the rule first and then running this code, each is recorded
in formal/lean/ClawBio/Prs/Findings.lean, and none is patched here: fixing
another skill's scoring is a scientific decision, not a test-suite one.
"""

from __future__ import annotations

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
# parse_vcf builds for indels and polyploid calls.
DIPLOID_SPELLINGS = [a + b for a in BASES for b in BASES]
REAL_SPELLINGS = (
    DIPLOID_SPELLINGS
    + [b for b in BASES]
    + ["ag", "aG", "Ag"]
    + ["--", "-", "", "00", "II", "DD", "ID", "I", "D"]
    + ["ATAT", "AAT", "ATA", "GGG", "AAA", "ATT"]
)

genotype_st = st.sampled_from(REAL_SPELLINGS)
base_st = st.sampled_from(BASES)
weight_st = st.floats(min_value=-5.0, max_value=5.0, allow_nan=False, allow_infinity=False)


def make_variants(weights, effect_allele="A", freqs=None):
    out = []
    for i, w in enumerate(weights):
        v = {"rsid": f"rs{i}", "effect_allele": effect_allele, "effect_weight": w}
        if freqs is not None:
            v["allele_freq"] = freqs[i]
        out.append(v)
    return out


# --------------------------------------------------------------------------
# 1. Dosage
# --------------------------------------------------------------------------


@given(genotype=st.sampled_from(DIPLOID_SPELLINGS + list(BASES)), effect=base_st)
def test_dosage_of_a_well_formed_call_is_zero_one_or_two(genotype, effect):
    """`compute_allele_dosage` keeps its documented 0..2 range on real calls.

    Restricted to the one- and two-character spellings a SNP genotype has.
    The multi-character spellings parse_vcf produces are the subject of
    `test_dosage_never_exceeds_two`, below, which fails.
    """
    assert gwas_prs.compute_allele_dosage(genotype, effect) in (0, 1, 2)


@given(genotype=st.sampled_from(DIPLOID_SPELLINGS), effect=base_st, other=base_st)
def test_flipping_the_effect_allele_complements_the_dosage(genotype, effect, other):
    """Flipping which allele is the effect allele gives `2 - dosage`.

    Only for a genotype made of the variant's own two alleles: that
    hypothesis is `biallelicDiploid` in the Lean model, and dropping it makes
    the claim false, which is finding 2 below.
    """
    assume(effect != other)
    assume(set(genotype) <= {effect, other})
    forward = gwas_prs.compute_allele_dosage(genotype, effect)
    flipped = gwas_prs.compute_allele_dosage(genotype, other)
    assert flipped == 2 - forward


@given(genotype=genotype_st, effect=base_st, other=base_st)
def test_the_two_orientations_never_double_count_a_character(genotype, effect, other):
    """No allele slot is counted by both orientations.

    The two orientations of a variant partition the genotype's characters
    between them, so their dosages sum to at most the number of slots. For a
    well-formed biallelic call they sum to exactly two; every genotype where
    they sum to less carries a character belonging to neither declared
    allele, which is the signature of finding 2.
    """
    assume(effect != other)
    forward = gwas_prs.compute_allele_dosage(genotype, effect)
    flipped = gwas_prs.compute_allele_dosage(genotype, other)
    assert forward + flipped <= max(len(genotype), 1)


@given(genotype=genotype_st, effect=base_st)
def test_dosage_is_case_insensitive(genotype, effect):
    """A lowercase genotype or effect allele scores the same as uppercase."""
    assert gwas_prs.compute_allele_dosage(genotype.lower(), effect.lower()) == (
        gwas_prs.compute_allele_dosage(genotype.upper(), effect.upper())
    )


# --------------------------------------------------------------------------
# 2. The weighted sum
# --------------------------------------------------------------------------


@given(
    weights=st.lists(weight_st, min_size=1, max_size=20),
    genotypes=st.lists(genotype_st, min_size=1, max_size=20),
)
@settings(deadline=None)
def test_score_is_the_sum_of_its_contributions(weights, genotypes):
    """`raw_score` is exactly the sum of the per-variant contributions."""
    n = min(len(weights), len(genotypes))
    variants = make_variants(weights[:n])
    genotype_dict = {f"rs{i}": genotypes[i] for i in range(n)}
    out = gwas_prs.calculate_prs(genotype_dict, variants)
    assert out["raw_score"] == pytest.approx(
        sum(v["contribution"] for v in out["per_variant"]), abs=1e-9
    )
    assert out["variants_used"] + out["variants_missing"] == out["variants_total"]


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
    float it can only hold to within rounding, so the tolerance here is
    relative to the magnitude of the terms summed -- which is the honest
    statement, not a weakened one.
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


@given(
    weights=st.lists(weight_st, min_size=1, max_size=10),
    genotypes=st.lists(genotype_st, min_size=1, max_size=10),
)
@settings(deadline=None)
def test_more_effect_alleles_never_lower_a_positive_score(weights, genotypes):
    """More copies of a positively weighted allele never lower the score.

    AGENTS.md's "more evidence in one direction never moves the result the
    other way", for the scoring layer.
    """
    n = min(len(weights), len(genotypes))
    positives = [abs(w) for w in weights[:n]]
    variants = make_variants(positives)
    low = {f"rs{i}": "GG" for i in range(n)}
    high = {f"rs{i}": "AA" for i in range(n)}
    assert (
        gwas_prs.calculate_prs(high, variants)["raw_score"]
        >= gwas_prs.calculate_prs(low, variants)["raw_score"] - 1e-12
    )


# --------------------------------------------------------------------------
# 3. Percentiles and risk bands
# --------------------------------------------------------------------------


@given(percentile=st.floats(min_value=0.0, max_value=100.0))
def test_risk_band_is_monotone_in_the_percentile(percentile):
    """A higher percentile never lands in a lower risk band."""
    order = {"Low": 0, "Average": 1, "Elevated": 2, "High": 3}
    here = order[gwas_prs._assign_risk_category(percentile)]
    higher = order[gwas_prs._assign_risk_category(min(percentile + 1.0, 100.0))]
    assert higher >= here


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
    weights=st.lists(weight_st, min_size=3, max_size=12),
)
@settings(deadline=None)
def test_a_reported_percentile_is_a_real_percentile(raw, weights):
    """Whatever tier answers, a reported percentile lies in 0..100 and comes
    with a risk band, or the method says it is unavailable."""
    freqs = [0.3] * len(weights)
    out = gwas_prs.estimate_percentile(raw, "NOT_A_CURATED_PANEL", make_variants(weights, freqs=freqs))
    if out["method"] == "unavailable":
        assert out["percentile"] is None and out["risk_category"] is None
    else:
        assert 0.0 <= out["percentile"] <= 100.0
        assert out["risk_category"] in {"Low", "Average", "Elevated", "High"}


def test_empty_weights_do_not_produce_a_confident_score():
    """An empty scoring file produces no score and no percentile."""
    out = gwas_prs.calculate_prs({"rs0": "AA"}, [])
    assert out["raw_score"] == 0.0
    assert out["variants_total"] == 0
    assert out["overlap_fraction"] == 0.0
    pct = gwas_prs.estimate_percentile(0.0, "NOT_A_CURATED_PANEL", [])
    assert pct["method"] == "unavailable"
    assert pct["risk_category"] is None


# --------------------------------------------------------------------------
# Findings: rules this code does not keep.
# Each is reproduced by running the real code, not by reading it.
# --------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 1 (dosage out of range). compute_allele_dosage's docstring "
        "promises 'Dosage: 0, 1, or 2' and nothing bounds its loop over the "
        "genotype string's characters. clawbio.common.parsers.parse_vcf joins "
        "every called allele into one string and deliberately supports "
        "complete polyploid calls, so GT=1/1/1 at a biallelic SNP arrives as "
        "'GGG' and scores 3. This is the parse_vcf_matrix bug of AGENTS.md "
        "('1/2 gave 3') reached by a different road. Recorded, not patched: "
        "see formal/lean/ClawBio/Prs/Findings.lean."
    ),
)
def test_dosage_never_exceeds_two(tmp_path):
    """Reproduced end to end: a real VCF row through the real parser."""
    vcf = tmp_path / "polyploid.vcf"
    vcf.write_text(
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
        "1\t100\trs800\tA\tG\t.\t.\t.\tGT\t1/1/1\n"
    )
    genotypes = genotypes_to_simple(parse_vcf(vcf))
    assert genotypes["rs800"] == "GGG"  # three called alleles, joined
    dosages = [gwas_prs.compute_allele_dosage(g, "G") for g in REAL_SPELLINGS] + [
        gwas_prs.compute_allele_dosage(genotypes["rs800"], "G")
    ]
    assert max(dosages) <= 2, f"dosages seen: {sorted(set(dosages))}"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 2 (a genotype that is not a call in these alleles is still "
        "scored). calculate_prs decides a variant is usable with "
        "'rsid in genotype_dict' and nothing else. other_allele is parsed and "
        "stored by parse_scoring_file and never consulted, so a no-call "
        "('--', '0', 23andMe's I/D), a tri-allelic call and a genotype on the "
        "opposite strand all take the same branch as a genuine reference "
        "homozygote: dosage 0, counted in variants_used and in "
        "overlap_fraction, reported with status 'scored'. Recorded, not "
        "patched."
    ),
)
@given(genotype=st.sampled_from(REAL_SPELLINGS))
@example(genotype="--")
@example(genotype="II")
def test_a_scored_genotype_consists_of_the_variants_own_alleles(genotype):
    out = gwas_prs.calculate_prs({"rs0": genotype}, make_variants([0.5]))
    detail = out["per_variant"][0]
    if detail["status"] == "scored":
        assert set(genotype.upper()) <= {"A", "G"}, (
            f"{genotype!r} scored as dosage {detail['dosage']} against "
            f"effect allele A / other allele G"
        )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 3 (an indel's reference copies are counted as effect "
        "alleles). parse_vcf spells a genotype by concatenating allele "
        "strings, and compute_allele_dosage compares one character at a "
        "time. At REF=AT ALT=A -- a one-base deletion, written with the "
        "anchor base -- a hom-reference call becomes 'ATAT', and a scoring "
        "file whose effect allele is the deletion 'A' matches the A of each "
        "reference copy: dosage 2 for a person carrying no copy of the "
        "effect allele. A het call 'AAT' scores 2 as well. The sign is the "
        "opposite of finding 1 and the cause is the same: characters are "
        "counted, not alleles."
    ),
)
def test_indel_reference_copies_are_not_counted_as_effect_alleles(tmp_path):
    vcf = tmp_path / "indel.vcf"
    vcf.write_text(
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
        "1\t200\trs900\tAT\tA\t.\t.\t.\tGT\t0/0\n"
        "1\t300\trs901\tAT\tA\t.\t.\t.\tGT\t0/1\n"
    )
    genotypes = genotypes_to_simple(parse_vcf(vcf))
    assert genotypes["rs900"] == "ATAT"  # the hom-reference call, as spelled
    # Effect allele "A" is the deletion. The person has zero copies of it at
    # rs900 and one at rs901.
    assert gwas_prs.compute_allele_dosage(genotypes["rs900"], "A") == 0
    assert gwas_prs.compute_allele_dosage(genotypes["rs901"], "A") == 1


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 4 (NaN weight yields a confident 'High'). "
        "parse_scoring_file converts the weight column with float(), which "
        "accepts 'NaN' and 'inf', so a malformed or sentinel weight enters "
        "the sum. raw_score becomes nan, the z-score and percentile become "
        "nan, and _assign_risk_category's 'percentile <= threshold' chain is "
        "False for every band, so it falls through to its final 'High'. The "
        "report then states a High risk category beside a nan percentile. "
        "AGENTS.md's first property: NaN never produces a confident result."
    ),
)
def test_a_nan_weight_does_not_produce_a_risk_category(tmp_path):
    scoring = tmp_path / "score.txt"
    scoring.write_text(
        "#pgs_id=TEST\n"
        "rsID\teffect_allele\teffect_weight\tallelefrequency_effect\n"
        "rs1\tA\tNaN\t0.3\nrs2\tA\t0.1\t0.3\nrs3\tA\t0.2\t0.3\n"
    )
    variants = gwas_prs.parse_scoring_file(scoring)
    assert any(math.isnan(v["effect_weight"]) for v in variants)
    out = gwas_prs.calculate_prs({"rs1": "AA", "rs2": "AA", "rs3": "AA"}, variants)
    assert math.isnan(out["raw_score"])
    pct = gwas_prs.estimate_percentile(out["raw_score"], "CLAWBIO-BC-77", variants)
    assert pct["risk_category"] is None, (
        f"nan score reported as risk_category {pct['risk_category']!r} "
        f"with percentile {pct['percentile']!r}"
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 5 (the allele-frequency percentile is computed from fewer "
        "variants than the score). estimate_percentile's tier 2 builds its "
        "null distribution from the variants that have a usable "
        "allelefrequency_effect -- as few as three -- but compares it with a "
        "raw_score summed over the whole panel. With 3 of 77 frequencies "
        "present the z-score is 135 and the percentile is 100.0, 'High', "
        "reported as method 'allele_frequency_estimate' with no indication "
        "that 74 of the panel's variants are outside the reference "
        "distribution it was placed in."
    ),
)
def test_percentile_is_not_estimated_from_a_fraction_of_the_panel():
    weights = [0.1] * 77
    freqs = [0.3 if i < 3 else None for i in range(77)]
    variants = []
    for i, (w, f) in enumerate(zip(weights, freqs, strict=True)):
        v = {"rsid": f"rs{i}", "effect_allele": "A", "effect_weight": w}
        if f is not None:
            v["allele_freq"] = f
        variants.append(v)
    genotypes = {f"rs{i}": "AA" for i in range(77)}
    out = gwas_prs.calculate_prs(genotypes, variants)
    pct = gwas_prs.estimate_percentile(out["raw_score"], "NOT_A_CURATED_PANEL", variants)
    assert pct["method"] == "unavailable" or abs(pct["z_score"]) < 6, (
        f"z={pct['z_score']} percentile={pct['percentile']} "
        f"from {sum(1 for v in variants if 'allele_freq' in v)} of "
        f"{len(variants)} variants"
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 6 (the null distribution ignores which variants were "
        "genotyped). tier 2's expected score sums 2*freq*weight over every "
        "variant with a frequency, including the ones the genotype file does "
        "not carry, which contributed 0 to raw_score. A panel genotyped at "
        "10% overlap is therefore compared with a full-panel expectation: "
        "eight variants, every one homozygous for the effect allele -- the "
        "highest-risk genotype available -- come out at the 0.0th percentile, "
        "'Low'. The --min-overlap gate mitigates this but defaults below the "
        "coverage where it bites."
    ),
)
def test_percentile_conditions_on_the_variants_actually_genotyped():
    variants = make_variants([0.1] * 77, freqs=[0.3] * 77)
    genotypes = {f"rs{i}": "AA" for i in range(8)}  # 8 of 77, all hom effect
    out = gwas_prs.calculate_prs(genotypes, variants)
    pct = gwas_prs.estimate_percentile(out["raw_score"], "NOT_A_CURATED_PANEL", variants)
    assert pct["risk_category"] != "Low", (
        f"every genotyped variant homozygous for the effect allele, reported "
        f"{pct['risk_category']!r} at percentile {pct['percentile']!r} "
        f"(overlap {out['overlap_fraction']:.2f})"
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 7 (the risk band is assigned from a percentile the report "
        "never shows). estimate_percentile reports round(pct, 1) but passes "
        "the unrounded pct to _assign_risk_category. Two results that print "
        "the same percentile can print different bands, and one can print "
        "'95.0' beside 'High' when 95.0 is by the documented cutoff the top "
        "of 'Elevated'. Cosmetic next to findings 1 to 6, but it is the "
        "number a reader checks the band against."
    ),
)
@given(pct=st.floats(min_value=0.0, max_value=100.0))
@example(pct=95.04)
@example(pct=94.96)
def test_the_band_follows_the_percentile_the_report_prints(pct):
    assert gwas_prs._assign_risk_category(pct) == gwas_prs._assign_risk_category(
        round(pct, 1)
    )
