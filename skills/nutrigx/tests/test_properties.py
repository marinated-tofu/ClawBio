"""
test_properties.py — Hypothesis properties for NutriGx Advisor's scoring and
strand handling, and the counterexamples the Lean model in formal/lean found.

The properties here are the ones AGENTS.md asks of code that scores and
converts: NaN and empty input never produce a confident result, evidence for
one allele is never read from another, a conversion round-trips, more evidence
in one direction never moves the result the other way, and output does not
depend on input order.

Four of them do not hold. Each of those is an `xfail(strict=True)` with the
exact input, mirrored by a theorem in
formal/lean/ClawBio/Nutrigx/Findings.lean. Hypothesis generates at random, so
each failing property is pinned with `@example` as well.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from extract_genotypes import COMPLEMENT, extract_snp_genotypes  # noqa: E402
from parse_input import clean_genotype  # noqa: E402
from score_variants import compute_nutrient_risk_scores, snp_raw_score  # noqa: E402

PANEL_PATH = Path(__file__).parent.parent / "data" / "snp_panel.json"
PANEL = json.loads(PANEL_PATH.read_text())
BY_RSID = {s["rsid"]: s for s in PANEL}
DOMAINS = sorted({s["nutrient_domain"] for s in PANEL})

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


def counts_for(domain: str):
    return st.lists(
        st.sampled_from([-1, 0, 1, 2]),
        min_size=len(domain_snps(domain)),
        max_size=len(domain_snps(domain)),
    )


# ── Properties that hold ──────────────────────────────────────────────────────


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


@given(domains, st.data())
@settings(deadline=None)
def test_more_risk_alleles_never_lower_the_score(domain, data):
    """More copies of a risk allele never lower the score or soften the category."""
    counts = data.draw(counts_for(domain))
    i = data.draw(st.integers(0, len(counts) - 1))
    if counts[i] < 0:
        return
    higher = list(counts)
    higher[i] = data.draw(st.integers(counts[i], 2))
    lo, hi = score_domain(domain, counts), score_domain(domain, higher)
    assert lo["score"] <= hi["score"]
    assert SEVERITY[lo["category"]] <= SEVERITY[hi["category"]]


@given(domains, st.data())
@settings(deadline=None)
def test_coverage_counts_account_for_every_snp(domain, data):
    counts = data.draw(counts_for(domain))
    result = score_domain(domain, counts)
    assert result["tested_snps"] + result["missing_snps"] == len(domain_snps(domain))
    assert result["coverage"] == f"{result['tested_snps']}/{len(domain_snps(domain))} SNPs tested"


@given(domains, st.data())
@settings(deadline=None)
def test_a_domain_with_no_calls_is_unknown(domain, data):
    """Empty input never produces a confident result."""
    counts = [-1] * len(domain_snps(domain))
    result = score_domain(domain, counts)
    assert result["score"] is None
    assert result["category"] == "Unknown"


@given(st.sampled_from([0, 1, 2]))
def test_raw_score_is_between_zero_and_one(k):
    assert 0.0 <= snp_raw_score(k) <= 1.0
    assert 0.0 <= snp_raw_score(k, inheritance="dominant_protective") <= 1.0


# ── Properties that do not hold ───────────────────────────────────────────────


@pytest.mark.xfail(
    reason=(
        "A genotype that the site cannot produce on either strand is scored as a "
        "confident heterozygous risk call. extract_snp_genotypes tries the plus "
        "strand, then the complement, and accepts the first reading that contains "
        "the risk allele; a mixed-strand genotype satisfies the second. At rs1801133 "
        "(MTHFR, ref C, risk T) the call 'AC' contains A, which is neither C nor T, "
        "and the function's own comment says that is what allele_mismatch is for — "
        "but it comes back status 'found', risk_count 1, normalised 'TG', a genotype "
        "the site cannot make. 162 of the 476 (SNP, genotype) pairs do this, every "
        "one of them scoring exactly one copy. Recorded, not patched: see "
        "formal/lean/ClawBio/Nutrigx/Findings.lean."
    ),
    strict=True,
)
@example("rs1801133", "AC")
@given(rsids, genotypes)
def test_evidence_is_never_read_from_an_allele_the_site_lacks(rsid, genotype):
    """Only a plus- or minus-strand reading of the SNP's own alleles is scored."""
    snp = BY_RSID[rsid]
    plus = {snp["ref_allele"], snp["risk_allele"]}
    minus = {COMPLEMENT[a] for a in plus}
    consistent = set(genotype) <= plus or set(genotype) <= minus
    if consistent:
        return
    assert call_one(rsid, genotype)["status"] != "found", genotype


@pytest.mark.xfail(
    reason=(
        "Missing SNPs are not neutral: compute_nutrient_risk_scores renormalises by "
        "the weight of the SNPs it actually scored, so one risk SNP out of four "
        "yields the maximum score. A patient typed only at rs174546 (FADS1), two "
        "copies, is reported omega3 10.0/10 'Elevated' with '1/4 SNPs tested' beside "
        "it; the same patient with the other three omega-3 SNPs typed and clear is "
        "3.08/10 'Low'. The advice printed for the Elevated tier reads 'Several "
        "variants associated with lower EPA/DHA conversion' when one variant was "
        "looked at. pharmgx-reporter emits 'Indeterminate (incomplete coverage)' in "
        "the same situation; nutrigx has no such tier. Recorded, not patched: see "
        "formal/lean/ClawBio/Nutrigx/Findings.lean."
    ),
    strict=True,
)
@example("omega3", [2, -1, -1, -1])
@given(domains, st.data())
@settings(deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_missing_calls_never_make_a_domain_look_worse(domain, data=None, counts=None):
    """Untyped SNPs never push a domain to a more severe category than typing
    them and finding no risk allele would."""
    if counts is None:
        counts = data.draw(counts_for(domain))
    if -1 not in counts or all(c < 0 for c in counts):
        return
    resolved = [0 if c < 0 else c for c in counts]
    partial, full = score_domain(domain, counts), score_domain(domain, resolved)
    assert SEVERITY[partial["category"]] <= SEVERITY[full["category"]], (counts, partial, full)


@pytest.mark.xfail(
    reason=(
        "The published score depends on the order of the rows in the SNP panel. "
        "weighted_sum is accumulated in panel order in binary floating point, and "
        "eight of the 780 domain inputs sit on an exact tie in the third decimal, so "
        "the accumulated error decides the last digit. vitamin_d with rs2228570 "
        "heterozygous and rs731236 and rs4588 homozygous risk is exactly 8.125, and "
        "publishes 8.13 in panel order but 8.12 if rs4588 is listed first. --panel "
        "accepts any row order, and the reproducibility bundle checksums the report, "
        "so the same genotypes and the same weights can produce two different "
        "hashes. No category moves on the shipped panel. Recorded, not patched: see "
        "formal/lean/ClawBio/Nutrigx/Findings.lean."
    ),
    strict=True,
)
@example("vitamin_d", [1, 2, 2], 2)
@given(domains, st.data(), st.integers(0, 3))
@settings(deadline=None)
def test_score_does_not_depend_on_panel_order(domain, data=None, first=0, counts=None):
    """Moving a row of the SNP panel does not change the score."""
    snps = domain_snps(domain)
    if counts is None:
        counts = data.draw(counts_for(domain))
    first = first % len(snps)
    reordered = [snps[first]] + [s for i, s in enumerate(snps) if i != first]
    recounts = [counts[first]] + [c for i, c in enumerate(counts) if i != first]
    assert score_domain(domain, counts, snps)["score"] == pytest.approx(
        score_domain(domain, recounts, reordered)["score"], abs=0, rel=0, nan_ok=True
    ), (domain, counts, first)


@pytest.mark.xfail(
    reason=(
        "A genotype call that clean_genotype accepts can abort the whole report. "
        "clean_genotype allows up to 32 bases, because a VCF call joins REF and ALT "
        "alleles and an indel can be several of them; extract_snp_genotypes then "
        "counts risk alleles with str.count, which has no diploid bound; and "
        "snp_raw_score raises ValueError on anything but 0, 1, 2 or None. Nothing "
        "catches it. A VCF line for rs1801133 with GT '1/1/1' parses to 'TTT', "
        "counts three copies, and api.run raises ValueError: Unexpected "
        "risk_count=3 — no report, no partial result, no warning naming the row. A "
        "triploid or over-called genotype should be a failed call, not a crash. "
        "Recorded, not patched: see formal/lean/ClawBio/Nutrigx/Findings.lean."
    ),
    strict=True,
)
@example("TTT")
@given(st.text(alphabet="ACGT", min_size=2, max_size=8))
def test_any_accepted_genotype_can_be_scored(genotype):
    """Anything clean_genotype accepts is scored or refused, never raised on."""
    assert clean_genotype(genotype) == genotype
    call = call_one("rs1801133", genotype)
    snp_raw_score(call["risk_count"])


@pytest.mark.xfail(
    reason=(
        "A NaN weight produces a confident 'Low'. compute_nutrient_risk_scores "
        "branches on `max_possible > 0`, which is False for NaN, and then falls "
        "through to `score = 0.0` because something was scored — so a patient "
        "homozygous for MTHFR 677T is reported folate 0.0, 'Low'. An infinite weight "
        "gives score NaN, which compares False against both thresholds and lands on "
        "'Elevated', and serialises as the invalid JSON token NaN. json.load accepts "
        "the NaN and Infinity literals, so a --panel file can carry either. The same "
        "branch is reachable with a plain 0.0 weight. Recorded, not patched: see "
        "formal/lean/ClawBio/Nutrigx/Findings.lean."
    ),
    strict=True,
)
@example(float("nan"))
@given(st.sampled_from([float("nan"), float("inf"), 0.0]))
def test_nan_weight_never_produces_a_confident_category(weight):
    snp = dict(BY_RSID["rs1801133"], weight=weight)
    result = score_domain("folate", [2], [snp])
    assert result["category"] == "Unknown" or (
        result["score"] is not None and not math.isnan(result["score"]) and result["score"] > 0
    ), result
