"""Check gwas-prs against the Lean model of its scoring core.

formal/lean/ClawBio/Prs/ holds a Lean mirror of `decode_dosage`, the weighted
sum in `calculate_prs`, the tier choice of `estimate_percentile` and
`_assign_risk_category`. `ClawBio/Prs/Rules.lean` proves the rules that core
must keep, and `ClawBio/Prs/Json.lean` writes every input in the model's space,
with the model's answer, to formal/prs/expected.generated.json.

This test replays every one of those rows through the real Python and requires
identical output. It needs no Lean, so CI runs it on every PR; the proofs run
in their own job. A mismatch means the model and the implementation have
drifted apart, and whichever is wrong, the pair can no longer be trusted. See
formal/README.md.

Two things the model abstracts away are pinned here instead:

* The model is `Int` in micro-units (1e-6) and the Python is `float`, so
  scores are compared to within half a micro-unit rather than exactly.
* The model's alleles have no spelling. Every genotype is therefore replayed
  **twice**: once with the alleles of a plain SNP (A/G) and once with those of
  a one-base deletion written with its anchor base (A/AT), which is the
  spelling `parse_vcf` produces at an indel site and the one that used to make
  a hom-reference call score as a homozygous effect allele.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "gwas-prs"))

import gwas_prs as prs  # noqa: E402

EXPECTED = ROOT / "formal" / "prs" / "expected.generated.json"

TABLE = json.loads(EXPECTED.read_text())
SCALE = 10 ** TABLE["scale_exponent"]
# Half a micro-unit: the model's resolution, so anything the model can express
# is distinguished and nothing but float noise is let through.
TOL = 0.5 / SCALE

# How the model's abstract alleles are spelled. `effect` and `other` are the
# variant's own pair; `third` is any other base; `no_call` is a non-base
# character in the genotype slot. Kept in step with the comment on
# `genotypeSlots` in ClawBio/Prs/Score.lean.
SCHEMES = {
    "snp": {"effect": "A", "other": "G", "third": "C", "no_call": "-"},
    "indel": {"effect": "A", "other": "AT", "third": "C", "no_call": "-"},
}

VARIANTS = TABLE["variants"]
SCORINGS = TABLE["scorings"]
COVERAGES = TABLE["coverages"]
PERCENTILES = TABLE["percentiles"]


def spell(slots, scheme):
    """The genotype string the real parsers would hand to the scorer."""
    if slots is None:
        return None
    return "".join(SCHEMES[scheme][s] for s in slots)


def case_id(row):
    return row["genotype"]


def test_table_is_the_whole_input_space():
    """The committed table is the space the Lean theorems quantify over.

    425 variants (5 weights x 85 genotypes), 216 scorings (6 pool variants
    cubed), 112 coverages and 14 percentiles, matching `inputCount`,
    `scoringCount`, `coverageCount` and `percentileCount` in
    ClawBio/Prs/Rules.lean. A table that shrank would make every conformance
    claim below weaker without failing.
    """
    assert len(VARIANTS) == 425
    assert len(SCORINGS) == 216
    assert len(COVERAGES) == 112
    assert len(PERCENTILES) == 14
    assert len({v["genotype"] for v in VARIANTS}) == 4 * 4 + 4 + 4 * 4 * 4 + 1
    # Every genotype shape is represented, including the polyploid spelling
    # that used to score a dosage of 3.
    kinds = {v["genotype"].split(":")[0] for v in VARIANTS}
    assert kinds == {"diploid", "hemi", "triploid", "absent"}


# --- decode_dosage --------------------------------------------------------


@pytest.mark.parametrize("scheme", sorted(SCHEMES))
def test_dosage_matches_model(scheme):
    """Both orientations of every genotype agree with the model, in both
    spelling schemes. One test per scheme, so a failure names every genotype
    it disagrees on rather than only the first."""
    alleles = SCHEMES[scheme]
    effect, other = alleles["effect"], alleles["other"]
    mismatches = []
    for row in VARIANTS:
        genotype = spell(row["slots"], scheme)
        if genotype is None:  # absent: never reaches decode_dosage
            continue
        forward, _ = prs.decode_dosage(genotype, effect, other)
        flipped, _ = prs.decode_dosage(genotype, other, effect)
        if (forward, flipped) != (row["dosage"], row["flipped_dosage"]):
            mismatches.append(
                f"{case_id(row)} spelled {genotype!r}: model "
                f"{row['dosage']}/{row['flipped_dosage']} != code "
                f"{forward}/{flipped}"
            )
    assert mismatches == [], "\n".join(sorted(set(mismatches))[:10])


@pytest.mark.parametrize("scheme", sorted(SCHEMES))
def test_a_dosage_is_never_more_than_two(scheme):
    """No spelling in the space, polyploid ones included, scores above 2."""
    alleles = SCHEMES[scheme]
    for row in VARIANTS:
        genotype = spell(row["slots"], scheme)
        if genotype is None:
            continue
        dosage, _ = prs.decode_dosage(genotype, alleles["effect"], alleles["other"])
        assert dosage in (0, 1, 2, None), (case_id(row), genotype, dosage)


def test_the_indel_spelling_is_the_one_the_vcf_parser_produces():
    """The indel scheme is not a hypothetical. `REF=AT ALT=A` spelled by
    `clawbio.common.parsers.parse_vcf` is exactly `other + other` for a
    hom-reference call, which is how the model reads it."""
    from clawbio.common.parsers import genotypes_to_simple, parse_vcf

    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".vcf", delete=False) as fh:
        fh.write(
            "##fileformat=VCFv4.2\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
            "1\t200\trs900\tAT\tA\t.\t.\t.\tGT\t0/0\n"
            "1\t300\trs901\tAT\tA\t.\t.\t.\tGT\t0/1\n"
            "1\t400\trs902\tAT\tA\t.\t.\t.\tGT\t1/1\n"
        )
        path = fh.name
    genotypes = genotypes_to_simple(parse_vcf(path))
    assert genotypes["rs900"] == spell(["other", "other"], "indel")
    assert genotypes["rs901"] == spell(["other", "effect"], "indel")
    assert genotypes["rs902"] == spell(["effect", "effect"], "indel")


# --- calculate_prs, one variant at a time ---------------------------------


def one_variant_prs(row, scheme):
    alleles = SCHEMES[scheme]
    sv = [{
        "rsid": "rs1",
        "effect_allele": alleles["effect"],
        "other_allele": alleles["other"],
        "effect_weight": row["weight_units"] / SCALE,
    }]
    genotype = spell(row["slots"], scheme)
    genotypes = {} if genotype is None else {"rs1": genotype}
    return prs.calculate_prs(genotypes, sv)


@pytest.mark.parametrize("scheme", sorted(SCHEMES))
def test_single_variant_contribution_matches_model(scheme):
    """`calculate_prs` agrees with the model on one variant: the
    contribution, the status, the dosage, and whether it counts as coverage."""
    mismatches = []
    for row in VARIANTS:
        out = one_variant_prs(row, scheme)
        detail = out["per_variant"][0]
        expected_score = row["contribution_units"] / SCALE
        problems = []
        if abs(out["raw_score"] - expected_score) > TOL:
            problems.append(f"score {out['raw_score']} != {expected_score}")
        if detail["status"] != row["status"]:
            problems.append(f"status {detail['status']} != {row['status']}")
        if detail["dosage"] != row["dosage"]:
            problems.append(f"dosage {detail['dosage']} != {row['dosage']}")
        if out["variants_used"] != (1 if row["status"] == "scored" else 0):
            problems.append(f"variants_used {out['variants_used']}")
        if problems:
            mismatches.append(f"{case_id(row)}@{row['weight_units']}: " + "; ".join(problems))
    assert mismatches == [], "\n".join(mismatches[:10])


@pytest.mark.parametrize("scheme", sorted(SCHEMES))
def test_a_variant_that_is_not_a_call_is_not_coverage(scheme):
    """An unscorable variant contributes nothing and is not counted towards
    `overlap_fraction`. It used to take the reference-homozygote branch."""
    for row in VARIANTS:
        if row["status"] != "unscorable":
            continue
        out = one_variant_prs(row, scheme)
        assert out["raw_score"] == 0.0
        assert out["variants_used"] == 0
        assert out["variants_unscorable"] == 1
        assert out["overlap_fraction"] == 0.0
        assert out["per_variant"][0]["reason"] in prs.DOSAGE_REASON_TEXT


# --- calculate_prs over a whole scoring ------------------------------------


def build_scoring(row, scheme):
    """A genotype dict and a scoring-variant list for one modelled scoring."""
    alleles = SCHEMES[scheme]
    scoring_variants = []
    genotypes = {}
    for i, v in enumerate(row["variants"]):
        rsid = f"rs{i}"
        scoring_variants.append({
            "rsid": rsid,
            "effect_allele": alleles["effect"],
            "other_allele": alleles["other"],
            "effect_weight": v["weight_units"] / SCALE,
        })
        genotype = spell(v["slots"], scheme)
        if genotype is not None:
            genotypes[rsid] = genotype
    return genotypes, scoring_variants


@pytest.mark.parametrize("scheme", sorted(SCHEMES))
@pytest.mark.parametrize("i", range(len(SCORINGS)))
def test_score_matches_model(i, scheme):
    """Raw score and all three variant counts agree with the model."""
    row = SCORINGS[i]
    genotypes, scoring_variants = build_scoring(row, scheme)
    out = prs.calculate_prs(genotypes, scoring_variants)
    assert out["raw_score"] == pytest.approx(row["score_units"] / SCALE, abs=TOL)
    assert out["variants_used"] == row["variants_used"]
    assert out["variants_unscorable"] == row["variants_unscorable"]
    assert out["variants_missing"] == row["variants_missing"]
    assert out["variants_total"] == len(row["variants"])


@pytest.mark.parametrize("i", range(len(SCORINGS)))
def test_score_is_order_independent(i):
    """`scoreOrderIndependent` in Rules.lean, against the real Python.

    Proved in Lean for every permutation of every list, over `Int`. Over
    `float` it can only be true to within rounding, so the comparison carries
    the same half-micro-unit tolerance as the rest of the file.
    """
    row = SCORINGS[i]
    genotypes, scoring_variants = build_scoring(row, "snp")
    forward = prs.calculate_prs(genotypes, scoring_variants)["raw_score"]
    backward = prs.calculate_prs(genotypes, list(reversed(scoring_variants)))["raw_score"]
    assert backward == pytest.approx(row["reversed_score_units"] / SCALE, abs=TOL)
    assert forward == pytest.approx(backward, abs=TOL)


# --- estimate_percentile: which tier, and over how many variants -----------

CURATED_WITH_REFERENCE = "CLAWBIO-T2D-8"


def build_coverage(row):
    """Scoring variants and genotypes realising one modelled coverage.

    `n_total` variants, of which the first `n_scored` have a genotype that
    reads as a dosage and the rest are absent from the genotype file, and of
    those scored the first `n_with_freq` carry an effect allele frequency.
    """
    scoring_variants = []
    genotypes = {}
    for i in range(row["n_total"]):
        v = {
            "rsid": f"rs{i}",
            "effect_allele": "A",
            "other_allele": "G",
            "effect_weight": 0.1 + i * 0.01,
        }
        if i < row["n_with_freq"]:
            v["allele_freq"] = 0.3
        scoring_variants.append(v)
        if i < row["n_scored"]:
            genotypes[f"rs{i}"] = "AG"
    score_id = CURATED_WITH_REFERENCE if row["has_curated"] else "NOT_A_CURATED_PANEL"
    return score_id, genotypes, scoring_variants


@pytest.mark.parametrize("i", range(len(COVERAGES)))
def test_percentile_tier_matches_model(i):
    """The tier that answers, and how many variants it covers, agree with the
    model for every coverage in the space.

    This is findings 5 and 6: the percentile used to be computed from
    whichever rows carried a frequency, and from a full-panel reference even
    when most of the panel was missing.
    """
    row = COVERAGES[i]
    score_id, genotypes, scoring_variants = build_coverage(row)
    out = prs.calculate_prs(genotypes, scoring_variants)
    assert out["variants_used"] == row["n_scored"], row
    pct = prs.estimate_percentile(out["raw_score"], score_id, scoring_variants, out)
    assert pct["method"] == row["method"], (row, pct)
    if row["method"] == "unavailable":
        assert pct["percentile"] is None, (row, pct)
        assert pct["risk_category"] is None
        assert pct["reason"] in prs.PCT_REASON_TEXT
        assert row["variants_in_distribution"] == 0
    else:
        assert pct["percentile"] is not None, (row, pct)
        assert pct["variants_in_distribution"] == row["variants_in_distribution"]
        assert pct["risk_category"] in {"Low", "Average", "Elevated", "High"}


def test_a_percentile_is_never_reported_without_its_variant_count():
    """`percentileCoversExactlyTheScoredVariants`, restated: every row of the
    space that produces a percentile produces the count behind it, and it is
    the number of variants that were scored."""
    for i, row in enumerate(COVERAGES):
        score_id, genotypes, scoring_variants = build_coverage(row)
        out = prs.calculate_prs(genotypes, scoring_variants)
        pct = prs.estimate_percentile(out["raw_score"], score_id, scoring_variants, out)
        if pct["percentile"] is not None:
            assert pct["variants_in_distribution"] == out["variants_used"], row


# --- _assign_risk_category -------------------------------------------------


@pytest.mark.parametrize("row", PERCENTILES, ids=lambda r: str(r["percentile_hundredths"]))
def test_risk_band_matches_model(row):
    """Every modelled percentile lands in the band the model says, after the
    rounding the report applies. The pairs 2496/2504 and 9496/9504 are the
    ones that used to print one percentile with two different bands."""
    printed = round(row["percentile_hundredths"] / 100, 1)
    assert prs._assign_risk_category(printed) == row["band"]


def test_risk_bands_are_monotone_in_the_percentile():
    """`bandMonotone` in Rules.lean, restated against the Python.

    Proved in Lean for every integer percentile in tenths; checked here at
    every tenth of the reported scale.
    """
    order = {"Low": 0, "Average": 1, "Elevated": 2, "High": 3}
    ranks = [order[prs._assign_risk_category(p / 10)] for p in range(0, 1001)]
    assert ranks == sorted(ranks)


def test_cutoffs_land_on_the_lower_band():
    """`cutoffsLandOnTheLowerBand`: 25.0 is Low and 95.0 is Elevated.

    `_assign_risk_category` tests `percentile <= threshold`, so each cutoff
    belongs to the band below it. This is the documented side, and a report
    that moved 95.0 into "High" would be changing a clinical threshold.
    """
    assert prs._assign_risk_category(25.0) == "Low"
    assert prs._assign_risk_category(25.1) == "Average"
    assert prs._assign_risk_category(75.0) == "Average"
    assert prs._assign_risk_category(75.1) == "Elevated"
    assert prs._assign_risk_category(95.0) == "Elevated"
    assert prs._assign_risk_category(95.1) == "High"


def test_generated_constants_match_the_python():
    """The Lean constants were exported, not retyped.

    formal/scripts/export_prs.py writes ClawBio/Prs/Generated.lean from
    RISK_CATEGORIES and the bundled demo panel; `--check` in CI fails if the
    committed file is stale. This asserts the half of it the table exposes:
    the demo panel's weights are exactly representable at the model's scale,
    and the model's minimum variant count is the Python's.
    """
    panel = prs.parse_scoring_file(prs.curated_panel_path("CLAWBIO-T2D-8"))
    for v in panel:
        assert abs(v["effect_weight"] * SCALE - round(v["effect_weight"] * SCALE)) < 1e-6
    # The model's coverage space brackets MIN_VARIANTS_FOR_NORMAL_APPROX.
    scored = sorted({c["n_scored"] for c in COVERAGES})
    assert prs.MIN_VARIANTS_FOR_NORMAL_APPROX in scored
    assert prs.MIN_VARIANTS_FOR_NORMAL_APPROX - 1 in scored
