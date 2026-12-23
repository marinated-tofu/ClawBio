"""Known-answer tests for pharmgx-reporter.

Every expected value in this file comes from outside the repository: a CPIC
guideline table, a CPIC allele-functionality table, or arithmetic on the
activity scores those tables publish. None of it was read off this skill's
output.

Sources cited per test:

* CPIC CYP2C19 allele functionality and the CPIC clopidogrel guideline
  (Lee et al. 2022, Clin Pharmacol Ther 112:959-967).
* CPIC CYP2D6 genotype-to-phenotype standardisation (Caudle et al. 2020,
  Clin Transl Sci 13:116-124) and the CPIC codeine/tramadol guideline
  (Crews et al. 2021, Clin Pharmacol Ther 110:888-896).
* CPIC CYP2C9 and warfarin guideline (Johnson et al. 2017, Clin Pharmacol Ther
  102:397-404).
* CPIC statin guideline (Cooper-DeHoff et al. 2022, Clin Pharmacol Ther
  111:1007-1021).
* CPIC thiopurine guideline, TPMT and NUDT15 (Relling et al. 2019, Clin
  Pharmacol Ther 105:1095-1105).
* CPIC fluoropyrimidine guideline (Amstutz et al. 2018, Clin Pharmacol Ther
  103:210-216) and CPIC's DPYD diplotype-phenotype table.

Variant spellings used to build synthetic genotypes, with the external source
for the reference and alternate base:

* rs4244285 G>A, CYP2C19 c.681G>A (*2); CYP2C19 is transcribed from the plus
  strand, so the cDNA and genomic spellings agree.
* rs1799853 C>T, CYP2C9 c.430C>T (*2), and rs1057910 A>C, CYP2C9 c.1075A>C
  (*3); CYP2C9 is on the plus strand.
* rs4149056 T>C, SLCO1B1 c.521T>C (*5); SLCO1B1 is on the plus strand.
* rs3918290 C>T, DPYD c.1905+1G>A (*2A) on the minus strand.
* rs1142345 T>C, TPMT c.719A>G (*3C) on the minus strand.
* rs116855232 C>T, NUDT15 c.415C>T (*3).
* rs9923231, VKORC1 -1639G>A, written here on the gene (minus) strand as CPIC's
  warfarin table writes it.
"""

import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from pharmgx_reporter import (  # noqa: E402
    GENE_DEFS,
    GUIDELINES,
    PGX_SNPS,
    call_diplotype,
    call_phenotype,
    generate_report,
    get_warfarin_rec,
    lookup_drugs,
    lookup_single_drug,
    parse_file,
)

SKILL_DIR = Path(__file__).resolve().parent.parent


# ── helpers ───────────────────────────────────────────────────────────────────


def snps(**genotypes):
    """A pgx_snps mapping of the shape parse_file returns, for given rsIDs."""
    out = {}
    for rsid, genotype in genotypes.items():
        info = dict(PGX_SNPS[rsid])
        info["genotype"] = genotype
        out[rsid] = info
    return out


def profile(gene, pgx):
    diplotype = call_diplotype(gene, pgx)
    return {"diplotype": diplotype, "phenotype": call_phenotype(gene, diplotype)}


def classification_of(drug, profiles):
    """The bucket lookup_drugs puts `drug` in, for the given gene profiles."""
    for bucket, entries in lookup_drugs(profiles).items():
        for entry in entries:
            if entry["drug"] == drug:
                return bucket
    raise AssertionError(f"{drug} missing from the drug table")


def write_23andme(path, rows):
    """rows: (rsid, chrom, pos, genotype). Positions are not panel positions,
    so the build is not asserted and nothing is withheld on that account."""
    lines = ["# rsid\tchromosome\tposition\tgenotype"]
    lines += ["\t".join(str(c) for c in row) for row in rows]
    path.write_text("\n".join(lines) + "\n")
    return path


# ── CYP2C19 / clopidogrel ─────────────────────────────────────────────────────


def test_cyp2c19_star2_homozygote_is_poor_metabolizer():
    """CYP2C19 *2/*2 is a Poor Metabolizer: *2 has no function, so the activity
    score is 0. CPIC CYP2C19 allele functionality table; clopidogrel guideline
    (Lee 2022) Table 1."""
    pgx = snps(rs4244285="AA", rs4986893="GG", rs12248560="CC", rs28399504="AA")
    assert call_diplotype("CYP2C19", pgx) == "*2/*2"
    assert call_phenotype("CYP2C19", "*2/*2") == "Poor Metabolizer"


def test_cyp2c19_poor_metabolizer_must_not_get_standard_clopidogrel():
    """CPIC clopidogrel (Lee 2022): for a CYP2C19 poor metabolizer the
    recommendation is an alternative antiplatelet (prasugrel or ticagrelor),
    classified Strong. The report must not put clopidogrel in standard
    dosing."""
    profiles = {"CYP2C19": {"diplotype": "*2/*2", "phenotype": "Poor Metabolizer"}}
    assert classification_of("Clopidogrel", profiles) == "avoid"


def test_cyp2c19_ultrarapid_keeps_standard_clopidogrel():
    """CPIC clopidogrel (Lee 2022): ultrarapid and rapid metabolizers get label
    standard dosing; only reduced function drives the alternative. A skill that
    treated every non-normal phenotype as a caution would fail this."""
    profiles = {"CYP2C19": {"diplotype": "*17/*17", "phenotype": "Ultrarapid Metabolizer"}}
    assert classification_of("Clopidogrel", profiles) == "standard"


def test_cyp2c19_star17_homozygote_is_ultrarapid():
    """CPIC CYP2C19: *17 is an increased-function allele and *17/*17 is the
    Ultrarapid Metabolizer diplotype (CPIC CYP2C19 diplotype-phenotype
    table)."""
    pgx = snps(rs4244285="GG", rs4986893="GG", rs12248560="TT", rs28399504="AA")
    assert call_diplotype("CYP2C19", pgx) == "*17/*17"
    assert call_phenotype("CYP2C19", "*17/*17") == "Ultrarapid Metabolizer"


# ── CYP2D6 / codeine ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "diplotype,expected",
    [
        # Activity scores from Caudle 2020: *1 = 1, *2 = 1, *10 = 0.25,
        # *41 = 0.5, *4 and *6 = 0. NM is 1.25 to 2.25, IM above 0 to below
        # 1.25, PM is 0.
        ("*1/*1", "Normal Metabolizer"),      # 2.0
        ("*1/*10", "Normal Metabolizer"),     # 1.25
        ("*2/*41", "Normal Metabolizer"),     # 1.5
        ("*10/*10", "Intermediate Metabolizer"),  # 0.5
        ("*41/*41", "Intermediate Metabolizer"),  # 1.0
        ("*1/*4", "Intermediate Metabolizer"),    # 1.0
        ("*4/*4", "Poor Metabolizer"),            # 0
        ("*4/*6", "Poor Metabolizer"),            # 0
    ],
)
def test_cyp2d6_activity_score_phenotypes(diplotype, expected):
    """CPIC CYP2D6 genotype-to-phenotype standardisation, Caudle 2020 Table 2."""
    assert call_phenotype("CYP2D6", diplotype) == expected


@pytest.mark.parametrize("drug", ["Codeine", "Tramadol"])
@pytest.mark.parametrize("phenotype", ["Poor Metabolizer", "Ultrarapid Metabolizer"])
def test_codeine_and_tramadol_avoided_at_both_cyp2d6_extremes(drug, phenotype):
    """CPIC codeine/tramadol (Crews 2021): avoid codeine and tramadol in both
    CYP2D6 ultrarapid metabolizers (toxicity from fast morphine formation) and
    poor metabolizers (no analgesia). Both recommendations are Strong."""
    profiles = {"CYP2D6": {"diplotype": "*4/*4", "phenotype": phenotype}}
    assert classification_of(drug, profiles) == "avoid"


# ── CYP2C9, VKORC1 and warfarin ───────────────────────────────────────────────


def test_cyp2c9_star3_homozygote_is_poor_metabolizer():
    """CPIC CYP2C9 activity scores: *3 has no function, so *3/*3 scores 0 and
    is a Poor Metabolizer (CPIC CYP2C9 allele functionality table; warfarin
    guideline Johnson 2017)."""
    pgx = snps(rs1799853="CC", rs1057910="CC")
    assert call_diplotype("CYP2C9", pgx) == "*3/*3"
    assert call_phenotype("CYP2C9", "*3/*3") == "Poor Metabolizer"


def test_cyp2c9_star2_homozygote_is_intermediate_not_poor():
    """*2 is decreased, not no, function: *2/*2 has activity score 1.0, which
    CPIC calls Intermediate Metabolizer. CPIC CYP2C9 table, Johnson 2017."""
    pgx = snps(rs1799853="TT", rs1057910="AA")
    assert call_diplotype("CYP2C9", pgx) == "*2/*2"
    assert call_phenotype("CYP2C9", "*2/*2") == "Intermediate Metabolizer"


def test_vkorc1_minus1639_aa_is_high_warfarin_sensitivity():
    """CPIC warfarin (Johnson 2017): VKORC1 -1639 A/A predicts a low warfarin
    dose requirement, reported here as high warfarin sensitivity."""
    pgx = snps(rs9923231="AA")
    assert call_diplotype("VKORC1", pgx) == "AA"
    assert call_phenotype("VKORC1", "AA") == "High Warfarin Sensitivity"


def test_warfarin_guidance_requires_both_genes():
    """CPIC warfarin dosing is a two-gene algorithm (CYP2C9 and VKORC1,
    Johnson 2017). With VKORC1 untested no genotype-guided dose can be given,
    so the skill must say so rather than dose on CYP2C9 alone."""
    profiles = {
        "CYP2C9": {"diplotype": "*1/*1", "phenotype": "Normal Metabolizer"},
        "VKORC1": {"diplotype": "NOT_TESTED", "phenotype": "Indeterminate (not genotyped)"},
    }
    classification, note = get_warfarin_rec(profiles)
    assert classification == "indeterminate"
    assert "VKORC1" in note


def test_warfarin_high_sensitivity_plus_poor_metabolizer_is_not_standard():
    """CPIC warfarin: a CYP2C9 poor metabolizer with VKORC1 -1639 A/A needs a
    markedly reduced dose or an alternative agent, never a standard start
    (Johnson 2017, Table 2 / Figure 2)."""
    profiles = {
        "CYP2C9": {"diplotype": "*3/*3", "phenotype": "Poor Metabolizer"},
        "VKORC1": {"diplotype": "AA", "phenotype": "High Warfarin Sensitivity"},
    }
    classification, _ = get_warfarin_rec(profiles)
    assert classification in {"avoid", "caution"}
    assert classification_of("Warfarin", profiles) == classification


# ── SLCO1B1 / statins ─────────────────────────────────────────────────────────


def test_slco1b1_521cc_is_poor_function_and_simvastatin_is_avoided():
    """CPIC statins (Cooper-DeHoff 2022): SLCO1B1 c.521 C/C is poor function,
    and for simvastatin the recommendation in poor function is to prescribe an
    alternative statin, classified Strong."""
    pgx = snps(rs4149056="CC")
    assert call_diplotype("SLCO1B1", pgx) == "CC"
    assert call_phenotype("SLCO1B1", "CC") == "Poor Function"
    profiles = {"SLCO1B1": {"diplotype": "CC", "phenotype": "Poor Function"}}
    assert classification_of("Simvastatin", profiles) == "avoid"


def test_slco1b1_521tc_is_decreased_function_not_normal():
    """CPIC statins (Cooper-DeHoff 2022) renamed the heterozygote: c.521 T/C is
    decreased function, with a simvastatin dose cap rather than standard
    dosing."""
    pgx = snps(rs4149056="TC")
    assert call_phenotype("SLCO1B1", call_diplotype("SLCO1B1", pgx)) == "Decreased Function"
    profiles = {"SLCO1B1": {"diplotype": "TC", "phenotype": "Decreased Function"}}
    assert classification_of("Simvastatin", profiles) == "caution"


def test_rosuvastatin_is_not_as_restricted_as_simvastatin_in_poor_function():
    """CPIC statins (Cooper-DeHoff 2022): poor function caps rosuvastatin at
    20 mg a day, while simvastatin is replaced. The two must not be given the
    same bucket."""
    profiles = {"SLCO1B1": {"diplotype": "CC", "phenotype": "Poor Function"}}
    assert classification_of("Rosuvastatin", profiles) != classification_of(
        "Simvastatin", profiles
    )


# ── TPMT, NUDT15 and thiopurines ──────────────────────────────────────────────


def test_tpmt_star3c_heterozygote_is_intermediate_and_azathioprine_is_reduced():
    """CPIC thiopurines (Relling 2019): one no-function TPMT allele is an
    Intermediate Metabolizer, for whom azathioprine starts at 30-80 per cent of
    the normal dose - a reduced start, not a standard one and not an
    avoidance."""
    pgx = snps(rs1800460="CC", rs1142345="TC", rs1800462="CC")
    assert call_phenotype("TPMT", call_diplotype("TPMT", pgx)) == "Intermediate Metabolizer"
    profiles = {"TPMT": {"diplotype": "*1/*3C", "phenotype": "Intermediate Metabolizer"}}
    assert classification_of("Azathioprine", profiles) == "caution"


def test_tpmt_poor_metabolizer_azathioprine_is_avoided():
    """CPIC thiopurines (Relling 2019): in a TPMT poor metabolizer, consider an
    alternative non-thiopurine agent for non-malignant conditions; a standard
    dose is life-threatening myelosuppression."""
    profiles = {"TPMT": {"diplotype": "*3C/*3C", "phenotype": "Poor Metabolizer"}}
    assert classification_of("Azathioprine", profiles) == "avoid"


def test_nudt15_star3_homozygote_is_poor_metabolizer():
    """CPIC thiopurines (Relling 2019): NUDT15 *3 has no function, so *3/*3 is
    a Poor Metabolizer."""
    pgx = snps(rs116855232="TT", rs147390019="GG")
    assert call_diplotype("NUDT15", pgx) == "*3/*3"
    assert call_phenotype("NUDT15", "*3/*3") == "Poor Metabolizer"


# ── DPYD and fluoropyrimidines ────────────────────────────────────────────────


def test_dpyd_star2a_heterozygote_is_intermediate_and_fluorouracil_is_reduced():
    """CPIC fluoropyrimidines (Amstutz 2018): one no-function DPYD allele gives
    activity score 1.0, an Intermediate Metabolizer, started at 50 per cent of
    the standard dose."""
    pgx = snps(rs3918290="CT", rs55886062="TT", rs67376798="TT", rs75017182="TT")
    assert call_phenotype("DPYD", call_diplotype("DPYD", pgx)) == "Intermediate Metabolizer"
    profiles = {"DPYD": {"diplotype": "Normal/*2A", "phenotype": "Intermediate Metabolizer"}}
    assert classification_of("Fluorouracil", profiles) == "caution"


def test_dpyd_poor_metabolizer_fluorouracil_is_avoided():
    """CPIC fluoropyrimidines (Amstutz 2018): activity score 0 to 0.5 means
    avoid fluorouracil and capecitabine; the recommendation is Strong."""
    profiles = {"DPYD": {"diplotype": "*2A/*2A", "phenotype": "Poor Metabolizer"}}
    assert classification_of("Fluorouracil", profiles) == "avoid"
    assert classification_of("Capecitabine", profiles) == "avoid"


# ── genes the panel cannot see ────────────────────────────────────────────────


def test_hla_and_g6pd_drugs_are_not_claimed():
    """Abacavir (HLA-B*57:01), allopurinol (HLA-B*58:01), carbamazepine
    (HLA-A*31:01) and rasburicase (G6PD) all have CPIC guidelines, and none of
    their genes can be typed from this SNP panel. The drug table must not carry
    a recommendation for them."""
    for drug in ("Abacavir", "Allopurinol", "Carbamazepine", "Rasburicase"):
        assert drug not in GUIDELINES


def test_report_names_the_genes_this_panel_cannot_type(tmp_path):
    """CPIC publishes guidelines for HLA-B*57:01, HLA-B*58:01, HLA-A*31:01,
    G6PD and MT-RNR1; none is on a DTC SNP array in a usable form, so the
    report has to say which clinically relevant genes it did not look at."""
    pgx = snps(rs4244285="AA")
    profiles = {"CYP2C19": profile("CYP2C19", pgx)}
    report = generate_report(
        write_23andme(tmp_path / "p.txt", [("rs4244285", 10, 96541616, "AA")]),
        "23andme",
        1,
        pgx,
        profiles,
        lookup_drugs(profiles),
    )
    for gene in ("HLA-B", "G6PD", "MT-RNR1", "HLA-A"):
        assert gene in report


# ── genotype spellings a DTC file really carries ──────────────────────────────


def test_deletion_coded_genotype_is_not_read_as_homozygous_reference(tmp_path):
    """23andMe writes indel calls as D and I, not as bases. rs5030655 is the
    CYP2D6*6 single-base deletion (c.454delT), so a real file can carry DD
    there. D is not the reference base, and a patient homozygous for *6 is a
    CYP2D6 Poor Metabolizer (Caudle 2020: *6 has no function, activity score
    0), so reading DD as reference and reporting Normal Metabolizer is the
    opposite of the truth. The skill holds no D/I-to-base mapping, so the call
    must be withheld, not guessed."""
    path = write_23andme(
        tmp_path / "di.txt",
        [
            ("rs5030655", 22, 42525134, "DD"),
            ("rs3892097", 22, 42524947, "GG"),
            ("rs16947", 22, 42523943, "GG"),
            ("rs1065852", 22, 42526694, "GG"),
            ("rs28371725", 22, 42523805, "GG"),
        ],
    )
    _fmt, _total, pgx, _build = parse_file(path)
    assert "rs5030655" not in pgx, "an indel-coded call must not enter the panel"
    phenotype = call_phenotype("CYP2D6", call_diplotype("CYP2D6", pgx))
    assert "Normal Metabolizer" != phenotype
    assert "Indeterminate" in phenotype


def test_insertion_coded_genotype_is_also_withheld(tmp_path):
    """The same for I: rs41303343 is the CYP3A5*7 insertion (T>TA), and an
    array file spells it II or DI. Neither letter is a base this skill can
    score."""
    path = write_23andme(
        tmp_path / "ii.txt",
        [
            ("rs776746", 7, 99270539, "AA"),
            ("rs10264272", 7, 99276635, "GG"),
            ("rs41303343", 7, 99245914, "II"),
        ],
    )
    _fmt, _total, pgx, _build = parse_file(path)
    assert "rs41303343" not in pgx
    assert "Indeterminate" in call_phenotype("CYP3A5", call_diplotype("CYP3A5", pgx))


@settings(deadline=None, max_examples=60)
@given(
    letters=st.lists(st.sampled_from("DI"), min_size=1, max_size=2),
    rsid=st.sampled_from(sorted(PGX_SNPS)),
)
def test_no_indel_code_ever_reaches_the_panel(tmp_path_factory, letters, rsid):
    """Property: no genotype written in D/I notation is ever accepted for any
    panel SNP. The reference base of every panel variant is A, C, G or T (dbSNP
    / CPIC allele definition tables), so a D or I call carries no information
    this skill can use and must never be counted as a reference call."""
    path = write_23andme(
        tmp_path_factory.mktemp("di") / "p.txt",
        [(rsid, 1, 12345, "".join(letters))],
    )
    _fmt, _total, pgx, _build = parse_file(path)
    assert rsid not in pgx


# ── what the report says about itself ─────────────────────────────────────────


def test_methodology_counts_match_the_panel_that_ran(tmp_path):
    """The report's methodology section states the size of the panel and the
    drug table. Those are facts about this run, so they must be the real
    counts: the header already prints 'Pharmacogenomic SNPs found: n/N' and
    'Drugs assessed', and a methodology section that disagrees with the header
    of the same report tells the reader something false about what was
    searched."""
    pgx = snps(rs4244285="AA")
    profiles = {"CYP2C19": profile("CYP2C19", pgx)}
    report = generate_report(
        write_23andme(tmp_path / "p.txt", [("rs4244285", 10, 96541616, "AA")]),
        "23andme",
        1,
        pgx,
        profiles,
        lookup_drugs(profiles),
    )
    genes = sorted({info["gene"] for info in PGX_SNPS.values()})
    assert "## Methods" in report
    methodology = report.split("## Methods")[-1]
    assert f"{len(PGX_SNPS)} pharmacogenomic variants" in methodology
    assert f"{len(genes)} genes" in methodology
    assert f"{len(GUIDELINES)} drugs" in methodology
    # And the numbers the skill really carries, so a later edit to the tables
    # without an edit to the prose cannot pass this test either.
    assert len(PGX_SNPS) == 33
    assert len(genes) == 13
    assert len(GUIDELINES) == 59


def test_every_panel_gene_has_a_phenotype_table():
    """A gene whose SNPs are parsed but which has no diplotype-phenotype table
    would be reported with a diplotype and no phenotype. CPIC publishes a
    phenotype table for every gene on this panel except CYP1A2 and MTHFR, which
    the skill labels with DPWG activity tiers instead; either way a table has to
    exist."""
    panel_genes = {info["gene"] for info in PGX_SNPS.values()}
    for gene in panel_genes:
        assert gene in GENE_DEFS
        assert GENE_DEFS[gene]["phenotypes"], gene


# ── single-drug mode ──────────────────────────────────────────────────────────


def test_single_drug_lookup_reports_the_gene_cpic_names():
    """CPIC pairs clopidogrel with CYP2C19 and simvastatin with SLCO1B1. The
    single-drug card must name that gene, so a user cannot be told about a
    phenotype from an unrelated gene."""
    profiles = {
        "CYP2C19": {"diplotype": "*2/*2", "phenotype": "Poor Metabolizer"},
        "SLCO1B1": {"diplotype": "CC", "phenotype": "Poor Function"},
    }
    assert lookup_single_drug("Clopidogrel", profiles)["gene"] == "CYP2C19"
    assert lookup_single_drug("Simvastatin", profiles)["gene"] == "SLCO1B1"


def test_single_drug_lookup_for_an_untyped_gene_is_indeterminate():
    """With no CYP2C19 result there is no basis for a clopidogrel
    recommendation; CPIC guidance is conditioned on the phenotype."""
    result = lookup_single_drug("Clopidogrel", {})
    assert result["classification"] == "indeterminate"
