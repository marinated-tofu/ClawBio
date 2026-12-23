"""
test_nutrigx_known_answers.py — expected values from outside this repository.

Every expected value below comes from a paper, a guideline table or arithmetic
done by hand on the panel's own published weights; none was copied from the
skill's output. Sources are cited in each test's docstring.
"""

import json
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from extract_genotypes import extract_snp_genotypes  # noqa: E402
from generate_report import RECOMMENDATIONS, generate_report  # noqa: E402
from score_variants import compute_nutrient_risk_scores  # noqa: E402

PANEL_PATH = Path(__file__).parent.parent / "data" / "snp_panel.json"


def _panel():
    return json.loads(PANEL_PATH.read_text())


def _scores(genotypes: dict) -> dict:
    panel = _panel()
    calls = extract_snp_genotypes(genotypes, panel)
    return compute_nutrient_risk_scores(calls, panel)


def _report(genotypes: dict, tmp_path: Path) -> str:
    panel = _panel()
    calls = extract_snp_genotypes(genotypes, panel)
    scores = compute_nutrient_risk_scores(calls, panel)
    generate_report(calls, scores, panel, tmp_path, figures=False)
    return (tmp_path / "nutrigx_report.md").read_text()


# ---------------------------------------------------------------------------
# Hand arithmetic over the panel's published weights
# ---------------------------------------------------------------------------


def test_vitamin_d_score_is_the_weighted_mean_by_hand():
    """Vitamin D composite from the panel's own weights, computed by hand.

    Panel weights: rs2228570 0.60, rs731236 0.55, rs4588 0.45. Genotypes
    TC (1 risk copy -> 0.5), CC (2 -> 1.0), CA (1 -> 0.5) give
    0.5*0.60 + 1.0*0.55 + 0.5*0.45 = 0.30 + 0.55 + 0.225 = 1.075 over a
    maximum of 0.60 + 0.55 + 0.45 = 1.60, i.e. 1.075 / 1.60 * 10 = 6.71875,
    which rounds to 6.72 on the published two-decimal scale.
    """
    vit_d = _scores({"rs2228570": "TC", "rs731236": "CC", "rs4588": "CA"})["vitamin_d"]
    assert vit_d["score"] == pytest.approx(6.72, abs=0.01)
    assert vit_d["tested_snps"] == 3


def test_mthfr_677tt_folate_score_by_hand():
    """MTHFR 677TT with wild-type 1298 and MTR: 0.85 / 1.75 * 10 = 4.857 -> 4.86.

    rs1801133 (MTHFR 677C>T, Frosst et al. 1995, Nat Genet 10:111-113,
    PMID 7647779 — the PMID the panel itself cites) homozygous T scores 1.0 at
    weight 0.85; rs1801131 AA and rs1805087 AA carry no risk copies and
    contribute 0 at weights 0.50 and 0.40.
    """
    folate = _scores({"rs1801133": "TT", "rs1801131": "AA", "rs1805087": "AA"})["folate"]
    assert folate["score"] == pytest.approx(4.86, abs=0.01)


# ---------------------------------------------------------------------------
# ALDH2 rs671 — Brooks PJ et al., PLoS Med 2009;6(3):e1000050
# ---------------------------------------------------------------------------


def test_aldh2_heterozygote_is_not_told_alcohol_metabolism_is_standard(tmp_path):
    """An ALDH2*1/*2 heterozygote must not be told their alcohol handling is standard.

    Brooks PJ, Enoch M-A, Goldman D, Li T-K, Yokoyama A. "The Alcohol Flushing
    Response: An Unrecognized Risk Factor for Esophageal Cancer from Alcohol
    Consumption." PLoS Med 2009;6(3):e1000050. ALDH2*2 heterozygotes retain
    only partial ALDH2 activity, accumulate acetaldehyde when they drink, and
    are the group the paper identifies as carrying the greatest alcohol-related
    oesophageal cancer risk; the paper advises counselling them to limit
    alcohol. The composite alcohol score (one copy at weight 0.90 against
    rs1229984's 0.80 gives 0.45/1.70 = 2.65/10, a 'Low' tier) must not be
    turned into "standard alcohol metabolism, general guidelines apply".
    """
    report = _report({"rs671": "GA", "rs1229984": "GG"}, tmp_path)
    assert "Standard alcohol metabolism" not in report
    assert "ALDH2" in report
    lowered = report.lower()
    assert "acetaldehyde" in lowered


def test_aldh2_homozygote_report_states_absent_enzyme_activity(tmp_path):
    """ALDH2*2/*2 (rs671 A/A) has no detectable ALDH2 activity.

    Brooks et al. 2009 (above): Lys/Lys homozygotes "have no detectable ALDH2
    activity" and cannot consume significant amounts of alcohol. The report
    must say so rather than leaving the reader with the composite 'Moderate'
    tier text ("some acetaldehyde accumulation risk").
    """
    report = _report({"rs671": "AA", "rs1229984": "GG"}, tmp_path)
    lowered = report.lower()
    assert "no detectable aldh2 activity" in lowered or "no aldh2 activity" in lowered
    assert "avoid" in lowered


def test_aldh2_wild_type_keeps_the_standard_tier_text(tmp_path):
    """rs671 G/G with rs1229984 G/G carries no ALDH2 or ADH1B risk allele.

    The protection above must not fire for someone who has neither variant:
    Brooks et al. 2009 applies to *2 carriers only, so a non-carrier still gets
    the ordinary guidance. This is the check that a blanket warning would fail.
    """
    report = _report({"rs671": "GG", "rs1229984": "GG"}, tmp_path)
    assert "Normal acetaldehyde clearance" in report
    assert "ordinary drinking guidelines apply" in report
    assert "No detectable ALDH2 activity" not in report
    assert "partial ALDH2 deficiency" not in report


# ---------------------------------------------------------------------------
# CYP1A2 rs762551 — Cornelis MC et al., JAMA 2006;295:1135-1141 (PMID 16522833)
# ---------------------------------------------------------------------------


def test_cyp1a2_c_allele_carrier_is_not_called_a_fast_metaboliser(tmp_path):
    """One copy of the *1F (C) allele makes a slow caffeine metaboliser.

    Cornelis MC, El-Sohemy A, Kabagambe EK, Campos H. "Coffee, CYP1A2
    genotype, and risk of myocardial infarction." JAMA 2006;295:1135-1141
    (PMID 16522833), as summarised by Nature News 2006
    (doi:10.1038/news060306-9): carriers of one or two copies of *1F are slow
    metabolisers and only homozygotes for the other allele (rs762551 A/A) are
    fast. With rs4410790 C/C the composite caffeine score is
    0.5*0.85 / 1.25 * 10 = 3.4/10, a 'Low' tier, which must not be rendered as
    "Fast CYP1A2 metaboliser".
    """
    report = _report({"rs762551": "AC", "rs4410790": "CC"}, tmp_path)
    assert "Fast CYP1A2 metaboliser" not in report
    assert "rs762551" in report
    assert "slow" in report.lower()


def test_cyp1a2_aa_homozygote_may_be_called_fast(tmp_path):
    """rs762551 A/A is the genotype Cornelis 2006 classes as a fast metaboliser.

    Same source. The guard above must not suppress the call for the genotype
    that actually has it.
    """
    report = _report({"rs762551": "AA", "rs4410790": "CC"}, tmp_path)
    assert "fast caffeine metaboliser" in report.lower()
    assert "slow caffeine metaboliser" not in report.lower()


# ---------------------------------------------------------------------------
# MCM6 rs4988235 — Enattah NS et al., Nat Genet 2002;30:233-237 (PMID 11788828)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("genotype", ["AA", "AG", "GA"])
def test_lactase_persistence_alleles_score_zero(genotype):
    """One copy of -13910T (A on the panel's strand) is enough for persistence.

    Enattah NS et al. "Identification of a variant associated with adult-type
    hypolactasia." Nat Genet 2002;30:233-237 (PMID 11788828): the T allele is
    dominant for lactase persistence, so AA and AG adults digest lactose.
    """
    assert _scores({"rs4988235": genotype})["lactose"]["score"] == 0.0


def test_lactase_non_persistence_is_the_only_scored_genotype():
    """Only the -13910C/C homozygote (G/G here) is non-persistent (Enattah 2002)."""
    lactose = _scores({"rs4988235": "GG"})["lactose"]
    assert lactose["score"] == 10.0
    assert lactose["category"] == "Elevated"


# ---------------------------------------------------------------------------
# APOE — the ε2 allele lowers LDL-C, so it cannot raise a fat-risk score
# ---------------------------------------------------------------------------


def test_apoe_epsilon2_allele_does_not_raise_the_fat_metabolism_score():
    """rs7412 T is ε2, which lowers LDL-C; it must not be counted as fat risk.

    The panel's own entry for rs7412 records effect_direction
    "apoe_epsilon2_lower_ldl", and SKILL.md cites Minihane AM et al. (2015,
    Proc Nutr Soc) for ε4 — not ε2 — being the allele that raises LDL-C on a
    high saturated fat diet. Scoring the ε2-tagging allele as a risk allele in
    the fat_metabolism domain gave an ε2 carrier a higher dietary-fat risk than
    an ε3/ε3 homozygote, and at ε2/ε2 produced the 'Elevated' text "APOE ε4 or
    PPARG variants detected".
    """
    baseline = _scores({"rs7412": "CC", "rs1801282": "CC", "rs662799": "TT"})
    carrier = _scores({"rs7412": "CT", "rs1801282": "CC", "rs662799": "TT"})
    homozygote = _scores({"rs7412": "TT", "rs1801282": "CC", "rs662799": "TT"})
    assert carrier["fat_metabolism"]["score"] <= baseline["fat_metabolism"]["score"]
    assert homozygote["fat_metabolism"]["score"] <= baseline["fat_metabolism"]["score"]


def test_fat_metabolism_elevated_text_names_an_allele_in_the_domain():
    """The 'Elevated' fat text names APOE ε4, so the ε4 tag SNP must be scored there.

    rs429358 C is the ε4-tagging allele (Minihane AM et al. 2015, Proc Nutr
    Soc, cited in SKILL.md). A recommendation that says "APOE ε4 ... detected"
    must be driven by rs429358, not by the ε2 tag.
    """
    assert "ε4" in RECOMMENDATIONS["fat_metabolism"]["Elevated"]
    domains = {s["rsid"]: s["nutrient_domain"] for s in _panel()}
    assert domains.get("rs429358") == "fat_metabolism"


# ---------------------------------------------------------------------------
# FADS1 rs174546 — Juan J et al., Am J Clin Nutr 2018;107:826-833 (PMID 29722844)
# ---------------------------------------------------------------------------


def test_fads1_rs174546_risk_allele_is_the_minor_t_allele():
    """T, not C, is the allele associated with poorer ALA-to-EPA conversion.

    Juan J, Huang H, Jiang X, et al. "Joint effects of fatty acid desaturase 1
    polymorphisms and dietary polyunsaturated fatty acid intake on circulating
    fatty acid proportions." Am J Clin Nutr 2018;107(5):826-833, PMID 29722844:
    "the minor allele (T allele) of rs174546 in FADS1 was associated with higher
    proportions of ALA and lower proportions of EPA", and "those with relatively
    inefficient D5D enzymes (carriers of the T allele) will consequently have
    lower EPA proportions". The panel had ref_allele T and risk_allele C, which
    inverts the largest weight in the omega-3 domain: a T/T homozygote, the
    genotype with the least efficient conversion, scored zero risk copies and
    was told "No variants associated with lower EPA/DHA conversion."
    """
    entry = next(s for s in _panel() if s["rsid"] == "rs174546")
    assert entry["risk_allele"] == "T"
    assert entry["ref_allele"] == "C"


def test_fads1_tt_homozygote_scores_above_cc_for_omega3():
    """Same source: T/T must score higher omega-3 risk than C/C, not lower."""
    tt = _scores({"rs174546": "TT", "rs1535": "GG", "rs953413": "GG"})["omega3"]
    cc = _scores({"rs174546": "CC", "rs1535": "GG", "rs953413": "GG"})["omega3"]
    assert tt["score"] > cc["score"]
    assert cc["score"] == 0.0


# ---------------------------------------------------------------------------
# Guideline-anchored advice
# ---------------------------------------------------------------------------


def test_vitamin_d_advice_does_not_exceed_the_iom_reference_range():
    """No tier may tell a reader to hold 25(OH)D above the IOM concern level.

    Ross AC et al. "The 2011 Report on Dietary Reference Intakes for Calcium
    and Vitamin D from the Institute of Medicine: what clinicians need to
    know." J Clin Endocrinol Metab 2011;96:53-58 (PMC3046611): 50 nmol/L meets
    the needs of at least 97.5% of the population, and levels above 125 nmol/L
    "should raise concerns among clinicians about potential adverse effects".
    The 'Elevated' text used to instruct the reader to "maintain 25(OH)D >100
    nmol/L", a target no guideline supports and one that pushes toward the
    concern threshold.
    """
    for tier, text in RECOMMENDATIONS["vitamin_d"].items():
        assert ">100 nmol/L" not in text, tier
    elevated = RECOMMENDATIONS["vitamin_d"]["Elevated"]
    assert "50 nmol/L" in elevated
    assert "125 nmol/L" in elevated


def test_report_references_do_not_claim_cpic_as_a_source(tmp_path):
    """No panel SNP comes from a CPIC guideline.

    CPIC publishes drug-gene pharmacogenomic guidelines; none of the 27 panel
    SNPs is a CPIC gene-drug pair, and the panel's entries cite primary
    literature PMIDs instead. The report's References block claimed CPIC as a
    source.
    """
    report = _report({"rs1801133": "CT"}, tmp_path)
    assert "CPIC" not in report


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------


@settings(deadline=None, max_examples=40)
@given(
    copies=st.lists(st.sampled_from([0, 1, 2]), min_size=4, max_size=4),
    extra=st.sampled_from([0, 1, 2]),
)
def test_more_risk_copies_never_lower_a_domain_score(copies, extra):
    """More copies of a risk allele must never lower an additive domain's score.

    The antioxidant domain is four additive SNPs, so the composite is
    monotonic in each one by construction. This is the property that catches a
    sign error or a protective allele counted as risk.
    """
    rsids = ["rs4880", "rs1050450", "rs1800566", "rs4680"]
    panel = {s["rsid"]: s for s in _panel()}

    def geno(rsid, n):
        ref, risk = panel[rsid]["ref_allele"], panel[rsid]["risk_allele"]
        return {0: ref + ref, 1: ref + risk, 2: risk + risk}[n]

    base = {r: geno(r, n) for r, n in zip(rsids, copies)}
    raised = dict(base)
    raised[rsids[0]] = geno(rsids[0], max(copies[0], extra))

    low = _scores(base)["antioxidant"]["score"]
    high = _scores(raised)["antioxidant"]["score"]
    assert high >= low
