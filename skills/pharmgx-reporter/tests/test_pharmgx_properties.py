"""Hypothesis properties for pharmgx-reporter's genotype calling.

These run against the real code with real genotype strings, which is the half
the Lean proofs in formal/lean/ClawBio/Pharmgx cannot reach: those work on
alt-allele copy counts, so they say nothing about how a genotype string is
read in the first place. No-calls, strand flips, lowercase bases and
tri-allelic sites all live here.

AGENTS.md asks for a property test on maths and parsing code; the properties
below are drawn from its table of what to look for.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))

import pharmgx_reporter as pgx  # noqa: E402

STAR_GENES = sorted(
    name for name, g in pgx.GENE_DEFS.items() if g.get("type", "star") in ("star", "dpyd")
)

BASES = "ACGT"
slow = settings(deadline=None, suppress_health_check=[HealthCheck.too_slow])


def genotypes_for(gene: str, draw, alphabet: str = BASES):
    """A genotype string for each of a gene's SNPs, drawn from `alphabet`."""
    gdef = pgx.GENE_DEFS[gene]
    snps = {}
    for rsid in gdef["variants"]:
        a = draw(st.sampled_from(alphabet))
        b = draw(st.sampled_from(alphabet))
        snps[rsid] = {"genotype": a + b}
    return snps


@given(gene=st.sampled_from(STAR_GENES), data=st.data())
@slow
def test_call_is_total(gene, data):
    """Every genotype string over ACGT gets a diplotype and a phenotype.

    Neither call raises, and neither returns an empty string, whatever the
    chip reports. A crash here would take down a whole report.
    """
    snps = genotypes_for(gene, data.draw)
    diplotype = pgx.call_diplotype(gene, snps)
    phenotype = pgx.call_phenotype(gene, diplotype)
    assert isinstance(diplotype, str) and diplotype != ""
    assert isinstance(phenotype, str) and phenotype != ""


@given(gene=st.sampled_from(STAR_GENES), data=st.data())
@slow
def test_call_does_not_depend_on_snp_order(gene, data):
    """Reordering the SNPs in the input dict never changes the call.

    The dict is built from a parsed file, so its order follows the file's. A
    call that depends on it would differ between two files with the same
    genotypes.
    """
    snps = genotypes_for(gene, data.draw)
    reversed_snps = dict(reversed(list(snps.items())))
    assert pgx.call_diplotype(gene, snps) == pgx.call_diplotype(gene, reversed_snps)


@given(gene=st.sampled_from(STAR_GENES), data=st.data())
@slow
def test_genotype_allele_order_does_not_matter(gene, data):
    """`AG` and `GA` at the same SNP are the same genotype.

    Unphased data carries no order, so a call that reads one differs from the
    same patient's data written the other way round.
    """
    snps = genotypes_for(gene, data.draw)
    flipped = {rsid: {"genotype": v["genotype"][::-1]} for rsid, v in snps.items()}
    assert pgx.call_diplotype(gene, snps) == pgx.call_diplotype(gene, flipped)


@given(gene=st.sampled_from(STAR_GENES), data=st.data())
@slow
def test_no_call_is_not_read_as_a_variant(gene, data):
    """A no-call (`--`) never contributes a variant allele.

    Array files write a failed call as `--` or `00`. Counting either as an alt
    allele would invent a variant the patient may not carry.
    """
    gdef = pgx.GENE_DEFS[gene]
    rsid = data.draw(st.sampled_from(sorted(gdef["variants"])))
    no_call = data.draw(st.sampled_from(["--", "00", "NN"]))
    snps = {rsid: {"genotype": no_call}}
    diplotype = pgx.call_diplotype(gene, snps)
    detected_alleles = [v["allele"] for v in gdef["variants"].values()]
    named = [a for a in detected_alleles if a in diplotype.split("/")]
    assert named == [], f"{no_call} at {rsid} was read as {diplotype}"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "call_diplotype counts vdef['alt'].upper() in the genotype string without "
        "upper-casing the genotype, so a lowercase genotype loses every variant "
        "call: CYP1A2 'aa' is read as *1/*1 Normal Metabolizer where 'AA' is "
        "*1F/*1F Ultrarapid Metabolizer. Both entry points normalise first "
        "(parse_file and api.run both call .upper()), so a CLI run cannot reach "
        "this; api.py re-exports call_diplotype itself, so a caller of that can. "
        "The MTHFR branch of the same function does upper-case its input, which "
        "is what makes this look like an oversight rather than a decision. "
        "Recorded, not patched: see formal/README.md."
    ),
)
@given(gene=st.sampled_from(STAR_GENES), data=st.data())
@slow
def test_lowercase_genotypes_match_uppercase(gene, data):
    """A lowercase genotype calls the same as its uppercase form.

    Some exports use lowercase bases. Reading `a` as no variant where `A` is an
    alt allele silently turns a variant carrier into a wild type, which is the
    dangerous direction: it reports false reassurance.
    """
    snps = genotypes_for(gene, data.draw)
    lowered = {rsid: {"genotype": v["genotype"].lower()} for rsid, v in snps.items()}
    assert pgx.call_diplotype(gene, snps) == pgx.call_diplotype(gene, lowered)


@given(gene=st.sampled_from(STAR_GENES), data=st.data())
@slow
def test_phenotype_is_stable_under_recall(gene, data):
    """Calling the same diplotype twice gives the same phenotype.

    `call_phenotype` does string surgery with a regex; this pins it as a pure
    function of its argument.
    """
    snps = genotypes_for(gene, data.draw)
    diplotype = pgx.call_diplotype(gene, snps)
    assert pgx.call_phenotype(gene, diplotype) == pgx.call_phenotype(gene, diplotype)


@given(gene=st.sampled_from(STAR_GENES), data=st.data())
@slow
def test_untested_gene_is_indeterminate(gene, data):
    """A gene with no SNPs on the chip is never given a phenotype."""
    assume(gene is not None)
    diplotype = pgx.call_diplotype(gene, {})
    assert diplotype == "NOT_TESTED"
    assert pgx.call_phenotype(gene, diplotype).startswith("Indeterminate")


@given(
    desc=st.text(min_size=0, max_size=40),
)
def test_phenotype_to_key_never_crashes(desc):
    """`phenotype_to_key` maps any description to a key without raising.

    It is reached with whatever `call_phenotype` produced, including the
    `Unknown (unmapped diplotype: ...)` and `Indeterminate (...)` forms.
    """
    key = pgx.phenotype_to_key(desc)
    assert isinstance(key, str) and key != ""


@pytest.mark.parametrize("gene", STAR_GENES)
def test_every_gene_handles_an_all_reference_chip(gene):
    """A chip reporting the reference base at every SNP calls the wild type.

    A known-answer test: with no variant allele anywhere, the diplotype is the
    gene's own reference diplotype, which is what CPIC calls the default.
    """
    gdef = pgx.GENE_DEFS[gene]
    snps = {}
    for rsid, v in gdef["variants"].items():
        alt = v["alt"].upper()
        ref = "A" if alt != "A" else "G"
        snps[rsid] = {"genotype": ref * 2}
    diplotype = pgx.call_diplotype(gene, snps)
    expected = "Normal/Normal" if gdef.get("type") == "dpyd" else f"{gdef['ref']}/{gdef['ref']}"
    assert diplotype == expected
