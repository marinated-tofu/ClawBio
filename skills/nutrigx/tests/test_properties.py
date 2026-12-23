"""
test_properties.py — Hypothesis properties for NutriGx Advisor's scoring and
strand handling.

The properties here are the ones AGENTS.md asks of code that scores and
converts: NaN and empty input never produce a confident result, evidence for
one allele is never read from another, a conversion round-trips, more evidence
in one direction never moves the result the other way, and output does not
depend on input order.

Five of them used to fail. Each failing input is kept as an `@example` on the
property that found it, so the fix cannot silently come undone; the Lean
mirror in formal/lean/ClawBio/Nutrigx/ proves the same rules over the whole
enumerated input space.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from extract_genotypes import COMPLEMENT, extract_snp_genotypes  # noqa: E402
from parse_input import clean_genotype  # noqa: E402
from score_variants import (  # noqa: E402
    compute_nutrient_risk_scores,
    snp_raw_score,
    validate_panel,
)

PANEL_PATH = Path(__file__).parent.parent / "data" / "snp_panel.json"
PANEL = json.loads(PANEL_PATH.read_text())
BY_RSID = {s["rsid"]: s for s in PANEL}
DOMAINS = sorted({s["nutrient_domain"] for s in PANEL})

# The risk tiers, in order. "Indeterminate" is deliberately absent: it is not a
# tier between two others, it is the report declining to name one.
SEVERITY = {"Unknown": 0, "Low": 1, "Moderate": 2, "Elevated": 3}


def domain_snps(domain: str) -> list[dict]:
    return [s for s in PANEL if s["nutrient_domain"] == domain]


def is_palindromic(snp: dict) -> bool:
    return frozenset([snp["ref_allele"], snp["risk_allele"]]) in (
        frozenset(["A", "T"]),
        frozenset(["C", "G"]),
    )


def call_one(rsid: str, genotype: str, panel=PANEL) -> dict:
    return extract_snp_genotypes({rsid: genotype}, panel)[rsid]


def score_domain(domain: str, counts, snps=None) -> dict:
    """Score one domain from a risk-count vector; -1 means the SNP was not called."""
    snps = snps if snps is not None else domain_snps(domain)
    calls = {
        s["rsid"]: {
            "rsid": s["rsid"],
            "gene": s["gene"],
            "status": "found" if c >= 0 else "not_tested",
            "genotype": None,
            "normalised": None,
            "risk_allele": s["risk_allele"],
            "risk_count": c if c >= 0 else None,
            "nutrient_domain": domain,
        }
        for s, c in zip(snps, counts, strict=True)
    }
    return compute_nutrient_risk_scores(calls, snps)[domain]


rsids = st.sampled_from(sorted(BY_RSID))
bases = st.sampled_from("ACGT")
genotypes = st.builds(lambda a, b: a + b, bases, bases)
domains = st.sampled_from(DOMAINS)


@st.composite
def domain_and_counts(draw):
    """A nutrient domain with one risk-count state per SNP of that domain."""
    domain = draw(st.sampled_from(DOMAINS))
    n = len(domain_snps(domain))
    return domain, draw(
        st.lists(st.sampled_from([-1, 0, 1, 2]), min_size=n, max_size=n)
    )


def counts_for(domain: str):
    return st.lists(
        st.sampled_from([-1, 0, 1, 2]),
        min_size=len(domain_snps(domain)),
        max_size=len(domain_snps(domain)),
    )


# ── The call: strand handling ─────────────────────────────────────────────────


@given(rsids)
def test_homozygous_reference_never_scores_a_risk_allele(rsid):
    """A hom-ref call carries no risk allele, palindromic SNP or not.

    This is the FTO rs9939609 bug: flipping `TT` gave `AA` and scored two
    copies of the risk allele in a patient who had none.
    """
    snp = BY_RSID[rsid]
    call = call_one(rsid, snp["ref_allele"] * 2)
    assert call["status"] == "found"
    assert call["risk_count"] == 0


@given(rsids)
def test_homozygous_risk_always_scores_two(rsid):
    snp = BY_RSID[rsid]
    call = call_one(rsid, snp["risk_allele"] * 2)
    assert call["status"] == "found"
    assert call["risk_count"] == 2


@given(rsids, genotypes)
def test_strand_conversion_round_trips(rsid, genotype):
    """Complementing a genotype does not change the count read off it.

    A chip that reports the minus strand must get the same answer as one that
    reports the plus strand. Palindromic SNPs are excluded by construction:
    their two strands are indistinguishable, which is why the skill refuses to
    flip them.
    """
    snp = BY_RSID[rsid]
    if is_palindromic(snp):
        return
    flipped = "".join(COMPLEMENT[b] for b in genotype)
    assert call_one(rsid, genotype)["risk_count"] == call_one(rsid, flipped)["risk_count"]


@example("rs1801133", "AC")
@given(rsids, genotypes)
def test_evidence_is_never_read_from_an_allele_the_site_lacks(rsid, genotype):
    """Only a plus- or minus-strand reading of the SNP's own alleles is scored.

    `AC` at rs1801133 (MTHFR, ref C, risk T) carries an `A`, which the site has
    on neither strand alongside a `C`. It used to be normalised to `TG` and
    scored as one copy of 677T, because the risk allele was looked for base by
    base rather than in one strand reading of the whole call.
    """
    snp = BY_RSID[rsid]
    plus = {snp["ref_allele"], snp["risk_allele"]}
    minus = {COMPLEMENT[a] for a in plus}
    consistent = set(genotype) <= plus or set(genotype) <= minus
    if consistent:
        return
    assert call_one(rsid, genotype)["status"] == "allele_mismatch", genotype
    assert call_one(rsid, genotype)["risk_count"] is None


@given(rsids, genotypes)
def test_every_strand_consistent_call_is_scored(rsid, genotype):
    """Nothing a real chip can report for these SNPs is refused.

    The converse of the property above: over-correcting it would start
    rejecting valid calls.
    """
    snp = BY_RSID[rsid]
    plus = {snp["ref_allele"], snp["risk_allele"]}
    minus = {COMPLEMENT[a] for a in plus}
    if not (set(genotype) <= plus or set(genotype) <= minus):
        return
    call = call_one(rsid, genotype)
    assert call["status"] == "found"
    assert call["risk_count"] in (0, 1, 2)


@example("TTT")
@given(st.text(alphabet="ACGT", min_size=1, max_size=8))
def test_any_accepted_genotype_can_be_scored(genotype):
    """Anything `clean_genotype` accepts is scored or refused, never raised on.

    `clean_genotype` allows up to 32 bases, because a VCF call joins REF and
    ALT alleles. A VCF line for rs1801133 with GT `1/1/1` parses to `TTT` and
    counted three copies, which `snp_raw_score` rejects with a ValueError that
    nothing caught: one such row aborted the whole report.
    """
    assert clean_genotype(genotype) == genotype
    call = call_one("rs1801133", genotype)
    snp_raw_score(call["risk_count"])  # must not raise
    if len(genotype) != 2:
        assert call["status"] == "no_call"
        assert call["risk_count"] is None


# ── The score ─────────────────────────────────────────────────────────────────


@given(domains, st.data())
@settings(deadline=None)
def test_more_risk_alleles_never_lower_the_score(domain, data):
    """More copies of a risk allele never lower the score or soften the tier.

    The tier comparison is made only where both scorings named a tier:
    "Indeterminate" is not a rung on that ladder, and more evidence can move a
    domain onto or off it in either direction.
    """
    counts = data.draw(counts_for(domain))
    i = data.draw(st.integers(0, len(counts) - 1))
    if counts[i] < 0:
        return
    higher = list(counts)
    higher[i] = data.draw(st.integers(counts[i], 2))
    lo, hi = score_domain(domain, counts), score_domain(domain, higher)
    assert lo["score"] <= hi["score"]
    assert lo["score_range"][0] <= hi["score_range"][0]
    assert lo["score_range"][1] <= hi["score_range"][1]
    if lo["category"] in SEVERITY and hi["category"] in SEVERITY:
        assert SEVERITY[lo["category"]] <= SEVERITY[hi["category"]]


@given(domains, st.data())
@settings(deadline=None)
def test_coverage_counts_account_for_every_snp(domain, data):
    counts = data.draw(counts_for(domain))
    result = score_domain(domain, counts)
    assert result["tested_snps"] + result["missing_snps"] == len(domain_snps(domain))
    assert result["coverage"] == f"{result['tested_snps']}/{len(domain_snps(domain))} SNPs tested"


@given(domains)
def test_a_domain_with_no_calls_is_unknown(domain):
    """Empty input never produces a confident result."""
    result = score_domain(domain, [-1] * len(domain_snps(domain)))
    assert result["score"] is None
    assert result["category"] == "Unknown"
    assert result["score_range"] is None


@given(st.sampled_from([0, 1, 2]))
def test_raw_score_is_between_zero_and_one(k):
    assert 0.0 <= snp_raw_score(k) <= 1.0
    assert 0.0 <= snp_raw_score(k, inheritance="dominant_protective") <= 1.0


@example(("omega3", [2, -1, -1, -1]))
@given(domain_and_counts())
@settings(deadline=None)
def test_a_tier_is_only_named_when_the_untested_snps_cannot_change_it(case):
    """A domain gets a tier only when both ends of its range agree on one.

    A patient typed at one of the four omega-3 SNPs, two copies, used to be
    reported 10.0/10 Elevated — the same number as a patient homozygous for the
    risk allele at all four, and with the Elevated tier's advice, which reads
    "Several variants associated with lower EPA/DHA conversion".
    """
    domain, counts = case
    result = score_domain(domain, counts)
    if result["category"] == "Unknown":
        return
    low, high = result["score_range"]
    assert low <= result["score"] <= high
    spans_a_boundary = any(low < t <= high for t in (3.5, 6.5))
    if spans_a_boundary:
        assert result["category"] == "Indeterminate", (counts, result)
    else:
        assert result["category"] in SEVERITY, (counts, result)


@example(("vitamin_d", [1, 2, 2]), 2)
@given(domain_and_counts(), st.integers(0, 3))
@settings(deadline=None)
def test_score_does_not_depend_on_panel_order(case, first):
    """Moving a row of the SNP panel does not change the score.

    `weighted_sum` was accumulated in panel order in binary floating point, and
    eight of the 780 domain inputs sit on an exact tie in the third decimal, so
    the accumulated error decided the last digit: vitamin_d with rs2228570
    heterozygous and rs731236 and rs4588 homozygous risk is exactly 8.125, and
    published 8.13 in panel order but 8.12 with rs4588 listed first.
    """
    domain, counts = case
    snps = domain_snps(domain)
    first = first % len(snps)
    reordered = [snps[first]] + [s for i, s in enumerate(snps) if i != first]
    recounts = [counts[first]] + [c for i, c in enumerate(counts) if i != first]
    a, b = score_domain(domain, counts, snps), score_domain(domain, recounts, reordered)
    assert a["score"] == b["score"], (domain, counts, first)
    assert a["score_range"] == b["score_range"]
    assert a["category"] == b["category"]


@example(float("nan"))
@given(st.sampled_from([float("nan"), float("inf"), -float("inf"), 0.0, -1.0]))
def test_a_panel_weight_that_cannot_be_scored_is_refused(weight):
    """NaN, infinity and non-positive weights are refused, not scored.

    `max_possible > 0` is False for NaN, so a domain with a NaN weight fell
    through to a flat 0.0 and was reported "Low" — a patient homozygous for
    MTHFR 677T included. An infinite weight gave a score of NaN, which compares
    False against both thresholds and landed on "Elevated", and serialises as
    the invalid JSON token NaN.
    """
    snp = dict(BY_RSID["rs1801133"], weight=weight)
    with pytest.raises(ValueError, match="finite positive number"):
        validate_panel([snp])
    with pytest.raises(ValueError, match="finite positive number"):
        score_domain("folate", [2], [snp])


@given(st.sampled_from([0.4, 0.95, 1.0]))
def test_a_valid_weight_is_not_refused(weight):
    """The weight check does not reject the weights the shipped panel uses."""
    snp = dict(BY_RSID["rs1801133"], weight=weight)
    validate_panel([snp])
    assert score_domain("folate", [2], [snp])["score"] == 10.0


@given(domains, st.data())
@settings(deadline=None)
def test_every_score_is_a_finite_number_on_the_published_scale(domain, data):
    """No score reaches result.json as NaN or outside 0-10."""
    counts = data.draw(counts_for(domain))
    result = score_domain(domain, counts)
    for value in [result["score"], *(result["score_range"] or [])]:
        if value is None:
            continue
        assert math.isfinite(value)
        assert 0.0 <= value <= 10.0
    assert result["category"] in ("Low", "Moderate", "Elevated", "Indeterminate", "Unknown")
