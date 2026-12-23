"""Known answers for clinical-variant-reporter, each from a source outside this code.

Alleles, positions and ClinVar status: MyVariant.info (ClinVar copy) and Ensembl VEP REST,
read 2026-12-23. Rules: Richards et al. 2015 (PMC4544753), Abou Tayoun et al. 2018
(PMC6185798), Ghosh et al. 2018 (PMC6188666), Pejaver et al. 2022 (PMID 36413997) and the
ACMG SF v3.2 table.
"""
from __future__ import annotations

import gzip
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from acmg_engine import (  # noqa: E402
    ACMG_SF_V32_GENES, EvidenceCriterion, VariantEvidence, assign_sf_reportability,
    classify, classify_variant, evaluate_criteria,
)
from clinical_variant_reporter import (  # noqa: E402
    DEMO_VCF, VcfRecord, _extract_evidence_from_vep, _vcf_to_vep_region, annotate_variants_from_file,
    load_demo_evidence_cache, parse_vcf, read_vcf, run_classification, zygosity,
)
from self_audit import ABSTAIN_LABEL  # noqa: E402

SCRIPT = SKILL_DIR / "clinical_variant_reporter.py"
COLUMNS = "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO"


def _ev(**kw):
    return VariantEvidence(**{"chrom": "1", "pos": 100, "ref": "A", "alt": "G", **kw})


def _crit(ev, code):
    return next(c for c in evaluate_criteria(ev) if c.code == code)


def _rec(chrom="1", pos=100, ref="A", alt="G", gt=None, idx=1, vid=".", info=None):
    return VcfRecord(chrom=chrom, pos=pos, id=vid, ref=ref, alt=alt, qual=".", filt="PASS", info=info or {},
                     genotype=gt, sample={"GT": gt} if gt else None, alt_index=idx)


def _vcf(path, rows, header="##reference=GRCh38\n", columns=COLUMNS):
    path.write_text("##fileformat=VCFv4.2\n" + header + columns + "\n" + "".join(r + "\n" for r in rows))
    return path


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


# ---- ACMG SF v3.2 ----------------------------------------------------------

def test_sf_v32_list_is_the_published_one():
    """81 genes from the ACMG SF v3.2 table (cancer 28, cardiovascular 40, metabolic 4, other 9)."""
    cancer = "APC RET BRCA1 BRCA2 PALB2 SDHD SDHAF2 SDHC SDHB MAX TMEM127 BMPR1A SMAD4 TP53 MLH1 MSH2 MSH6 " \
             "PMS2 MEN1 MUTYH NF2 STK11 PTEN RB1 TSC1 TSC2 VHL WT1"
    cardio = "FBN1 TGFBR1 TGFBR2 SMAD3 ACTA2 MYH11 PKP2 DSP DSC2 TMEM43 DSG2 RYR2 CASQ2 TRDN TNNT2 LMNA FLNC TTN " \
             "BAG3 DES RBM20 TNNC1 COL3A1 LDLR APOB PCSK9 MYH7 MYBPC3 TNNI3 TPM1 MYL3 ACTC1 PRKAG2 MYL2 KCNQ1 " \
             "KCNH2 SCN5A CALM1 CALM2 CALM3"
    metabolic, other = "BTD GLA OTC GAA", "HFE ACVRL1 ENG RYR1 CACNA1S HNF1A RPE65 ATP7B TTR"
    published = set(" ".join((cancer, cardio, metabolic, other)).split())
    assert len(published) == 81
    assert ACMG_SF_V32_GENES == published


def _called(gene, cls="Pathogenic", zyg="het", **ev):
    cv = classify_variant(_ev(gene=gene, **ev))
    cv.classification, cv.zygosity = cls, zyg
    return cv


@pytest.mark.parametrize("variants, expected", [
    ([dict(gene="BRCA1")], [True]),
    ([dict(gene="BRCA1", cls="Uncertain Significance")], [False]),            # P/LP only
    ([dict(gene="MUTYH")], [False]),                                         # one hit is a carrier
    ([dict(gene="MUTYH", zyg="hom")], [True]),
    ([dict(gene="MUTYH"), dict(gene="MUTYH")], [True, True]),                 # "P/LP, 2 variants"
    ([dict(gene="HFE", hgvsp="p.Cys282Tyr", zyg="hom")], [True]),
    ([dict(gene="HFE", hgvsp="p.Cys282Tyr", zyg="het")], [False]),            # "homozygotes only"
    ([dict(gene="HFE", hgvsp="p.His63Asp", zyg="hom")], [False]),
    ([dict(gene="TTN", consequence="missense_variant")], [False]),            # truncating only
    ([dict(gene="TTN", consequence="stop_gained")], [True]),
    ([dict(gene="CDH1")], [False]),                                          # not on the list
])
def test_sf_v32_variants_to_report(variants, expected):
    """ACMG SF v3.2 table, column "Variants to report"."""
    called = [_called(**v) for v in variants]
    assign_sf_reportability(called)
    assert [cv.sf_reportable for cv in called] == expected


# ---- criteria --------------------------------------------------------------

def test_ba1_exception_list_blocks_hfe_h63d():
    """Ghosh 2018 Table 1 lists HFE p.His63Asp; gnomAD exomes AF 0.10924 is above 5%."""
    ev = _ev(gene="HFE", hgvsc="ENST00000357618.10:c.187C>G", gnomad_af=0.10924, is_missense=True)
    assert _crit(ev, "BA1").triggered is False
    assert classify_variant(ev).classification != "Benign"
    assert _crit(_ev(gene="TP53", hgvsc="x:c.215C>G", gnomad_af=0.668), "BA1").triggered is True


@pytest.mark.parametrize("consequence, exon, gene, triggered, strength", [
    ("stop_gained", "5/9", "PTEN", True, "very_strong"),
    ("stop_gained", "27/27", "BRCA2", True, "moderate"),     # last exon escapes NMD
    ("frameshift_variant", "27/27", "BRCA2", True, "moderate"),
    ("start_lost", "2/27", "BRCA2", True, "moderate"),       # never full PVS1
    ("splice_donor_variant", "", "DPYD", True, "very_strong"),
    ("splice_donor_region_variant", "", "MSH2", False, None),  # +3 is not canonical +/-1,2
    ("stop_gained", "5/40", "MYH7", False, None),            # named in the Richards PVS1 caveat
    ("stop_gained", "2/12", "PCSK9", False, None),           # LoF lowers cholesterol
])
def test_pvs1_strength(consequence, exon, gene, triggered, strength):
    """Richards 2015 Table 3 and the Abou Tayoun 2018 flowchart."""
    crit = _crit(_ev(consequence=consequence, exon=exon, gene=gene), "PVS1")
    assert crit.triggered is triggered
    if triggered:
        assert crit.strength == strength


def test_brca2_k3326x_is_not_called_pathogenic():
    """rs11571833: a stop gain, yet ClinVar Benign by expert panel (variation 38266)."""
    cached = load_demo_evidence_cache()["chr13:32398489:A:T"]
    assert cached["consequence"] == "stop_gained" and cached["clinvar_significance"] == "Benign"
    record = _rec("chr13", 32398489, "A", "T", gt="0/1")
    cv = run_classification([record], demo=True)[0][0]
    assert cv.classification == "Uncertain Significance"
    assert cv.clinvar_discordance == "ClinVar benign, automated call higher"


def test_tp53_r175h_split_predictors_do_not_abstain():
    """VEP for 17:7675088 C>T: CADD 25.9, SIFT "tolerated". One calibrated tool decides
    (Pejaver 2022: CADD >= 25.3 is PP3 supporting); it used to fire PP3 and BP4 together."""
    ev = _ev(is_missense=True, cadd_phred=25.9, sift_prediction="tolerated")
    assert _crit(ev, "PP3").triggered is True
    assert _crit(ev, "BP4").triggered is False


@pytest.mark.parametrize("sift, polyphen, pp3, bp4", [
    ("deleterious", "probably_damaging", True, False),
    ("tolerated", "benign", False, True),
    ("deleterious", "benign", False, False),
    ("deleterious", "", False, False),        # one tool is not "multiple lines"
    ("", "", False, False),
])
def test_without_cadd_both_predictors_must_agree(sift, polyphen, pp3, bp4):
    """Richards 2015 Table 3, PP3: "Multiple lines of computational evidence"."""
    ev = _ev(is_missense=True, sift_prediction=sift, polyphen_prediction=polyphen)
    assert (_crit(ev, "PP3").triggered, _crit(ev, "BP4").triggered) == (pp3, bp4)


def test_missing_evidence_supports_nothing():
    """No splice score is not "no splice impact", and no frequency lookup is not "absent"."""
    silent = _ev(consequence="synonymous_variant", is_synonymous=True)
    assert _crit(silent, "BP7").triggered is False
    assert "SpliceAI=0.0" in _crit(_ev(consequence="synonymous_variant", spliceai_max_delta=0.0), "BP7").source
    assert _crit(_ev(gnomad_queried=False), "PM2").triggered is False


def test_pm2_uses_the_highest_population():
    """BRCA2 c.5946del: 0.000291 overall but 0.00577 in Ashkenazi genomes (VEP, gnomadg_asj)."""
    assert _crit(_ev(gnomad_af=0.00005, gnomad_af_popmax=0.00577), "PM2").triggered is False


CODES = {"PVS1": ("very_strong", "pathogenic"), "PS1": ("strong", "pathogenic"), "PS3": ("strong", "pathogenic"),
         "PM1": ("moderate", "pathogenic"), "PM2": ("moderate", "pathogenic"), "PM5": ("moderate", "pathogenic"),
         "PP1": ("supporting", "pathogenic"), "PP2": ("supporting", "pathogenic"), "PP3": ("supporting", "pathogenic"),
         "PP5": ("supporting", "pathogenic"), "BS1": ("strong", "benign"), "BS2": ("strong", "benign"),
         "BP4": ("supporting", "benign"), "BP7": ("supporting", "benign")}
RANK = {"Uncertain Significance": 0, "Likely Pathogenic": 1, "Pathogenic": 2}


@given(st.sets(st.sampled_from([c for c in CODES if c[0] == "P"])), st.sampled_from([c for c in CODES if c[0] == "P"]))
def test_adding_pathogenic_evidence_never_lowers_the_class(codes, extra):
    """Every row of Richards Table 5 is a "greater than or equal" rule, so the call is monotonic."""
    def call(cs):
        return classify([EvidenceCriterion(c, True, *CODES[c], "s", "d") for c in cs])
    assert RANK[call(codes | {extra})] >= RANK[call(codes)]


# ---- VCF alleles to Ensembl regions ----------------------------------------

@pytest.mark.parametrize("record, region", [
    (("17", 7675088, "C", "T"), "17 7675088 7675088 C/T 1"),
    (("17", 43057062, "T", "TG"), "17 43057063 43057062 -/G 1"),      # Ensembl: end = start - 1
    (("13", 32340300, "GT", "G"), "13 32340301 32340301 T/- 1"),      # Ensembl start 32340301, T/-
    (("7", 117559590, "ATCT", "A"), "7 117559591 117559593 TCT/- 1"),
    (("1", 100, "CTT", "CT"), "1 101 101 T/- 1"),                     # padded ALT of CTT>C,CT
    (("1", 100, "CT", "CTT"), "1 101 100 -/T 1"),                     # padded insertion
    (("chrM", 100, "A", "G"), "MT 100 100 A/G 1"),
])
def test_vep_region(record, region):
    """Ensembl coordinates as VEP REST returned them for rs80357906 and rs80359550."""
    assert _vcf_to_vep_region(_rec(*record)) == region


BASES = st.text("ACGT", min_size=1, max_size=6)


@given(BASES, BASES, st.integers(1, 10**6))
def test_region_describes_the_same_edit(ref, alt, pos):
    """Applying the region's edit to the reference must give the VCF's alternate sequence."""
    if ref == alt:
        return
    _, start, end, alleles, _ = _vcf_to_vep_region(_rec("1", pos, ref, alt)).split()
    old, new = (a.replace("-", "") for a in alleles.split("/"))
    offset = int(start) - pos
    assert int(end) - int(start) + 1 == len(old)
    assert ref[offset:offset + len(old)] == old
    assert ref[:offset] + new + ref[offset + len(old):] == alt


# ---- reading a VEP result --------------------------------------------------

def test_frequency_is_read_for_this_allele_only_and_from_genomes_too():
    """A site-wide maximum gave a rare ALT the common ALT's frequency, hence BA1 Benign."""
    vep = {"most_severe_consequence": "intron_variant", "colocated_variants": [
        {"frequencies": {"T": {"gnomade": 0.40}, "G": {"gnomade": 0.00001, "gnomadg_afr": 0.002}}}]}
    ev = _extract_evidence_from_vep(vep, _rec())
    assert (ev.gnomad_af, ev.gnomad_af_popmax) == (0.00001, 0.002)
    genomes_only = {"colocated_variants": [{"frequencies": {"G": {"gnomadg": 0.30}}}]}
    ev = _extract_evidence_from_vep(genomes_only, _rec())
    assert ev.gnomad_af == 0.30 and _crit(ev, "PM2").triggered is False


def test_deletion_allele_keys():
    """Ensembl for rs80359550 (13:32340300 GT>G): frequency key "-", ClinVar string ":pathogenic"."""
    vep = {"most_severe_consequence": "frameshift_variant", "colocated_variants": [{
        "id": "rs80359550", "allele_string": "T/-", "clin_sig_allele": ":not_provided;:pathogenic;:risk_factor",
        "frequencies": {"-": {"gnomadg": 0.0001709, "gnomade": 0.0001361, "gnomadg_asj": 0.00577}}}]}
    ev = _extract_evidence_from_vep(vep, _rec("13", 32340300, "GT", "G"))
    assert ev.gnomad_af == 0.0001709 and ev.gnomad_af_popmax == 0.00577
    assert ev.clinvar_assertion.supports_pathogenic


def test_mane_transcript_beats_a_worse_effect_on_a_minor_isoform():
    """Abou Tayoun 2018: PVS1 needs a biologically relevant transcript."""
    vep = {"most_severe_consequence": "splice_donor_variant", "transcript_consequences": [
        {"transcript_id": "ENST_MINOR.1", "gene_symbol": "G", "consequence_terms": ["splice_donor_variant"]},
        {"transcript_id": "ENST_MANE.1", "gene_symbol": "G", "mane_select": "NM_1.1",
         "consequence_terms": ["intron_variant", "synonymous_variant"], "spliceai": {"DS_AG": 0.02, "DS_DL": 0.31, "DP_DL": -9}},
    ]}
    ev = _extract_evidence_from_vep(vep, _rec())
    assert (ev.transcript, ev.consequence, ev.is_lof) == ("ENST_MANE.1", "synonymous_variant", False)
    assert ev.spliceai_max_delta == 0.31


# ---- genotype, identity and build ------------------------------------------

PTEN_STOP = dict(chrom="chr10", pos=87933147, ref="C", alt="T")


@pytest.mark.parametrize("gt, zyg, code", [
    ("0/0", "not_carried", "NOT_CARRIED"), ("./.", "no_call", "NO_GENOTYPE_CALL"),
    ("0/2", "not_carried", "NOT_CARRIED"), ("0/1", "het", None), ("1|1", "hom", None), ("1", "hemi", None),
])
def test_a_variant_the_sample_does_not_carry_is_withheld(gt, zyg, code):
    """VCF 4.2: GT holds allele indexes, so 0/0 and 0/2 do not carry ALT 1."""
    record = _rec(**PTEN_STOP, gt=gt)
    assert zygosity(record) == zyg
    cv = run_classification([record], demo=True)[0][0]
    if code:
        assert cv.classification == ABSTAIN_LABEL and [v.code for v in cv.audit_violations] == [code]
    else:
        assert cv.classification == "Pathogenic"


def test_wrong_rsid_is_withheld():
    """rs121913296 was the demo's old label for PTEN c.388C>T; the record is rs121909224."""
    wrong = run_classification([_rec(**PTEN_STOP, gt="0/1", vid="rs121913296")], demo=True)[0][0]
    right = run_classification([_rec(**PTEN_STOP, gt="0/1", vid="rs121909224")], demo=True)[0][0]
    assert [v.code for v in wrong.audit_violations] == ["IDENTITY_MISMATCH"]
    assert right.classification == "Pathogenic"


def test_unannotated_variant_is_withheld_not_called_rare():
    cv = run_classification([_rec(gt="0/1")], demo=True)[0][0]
    assert cv.classification == ABSTAIN_LABEL
    assert "PM2" not in cv.triggered_codes


@pytest.mark.parametrize("header, build", [
    ("##reference=file:///ref/hs37d5.fa\n", "GRCh37"),
    ("##contig=<ID=chr1,length=249250621>\n", "GRCh37"),       # GRCh37 chr1 length
    ("##contig=<ID=1,length=248956422>\n", "GRCh38"),          # GRCh38 chr1 length
    ("##contig=<ID=1,length=5,assembly=hg19>\n", "GRCh37"),
    ("", None),
])
def test_build_is_read_from_the_header(tmp_path, header, build):
    assert read_vcf(_vcf(tmp_path / "a.vcf", [], header))[1].assembly == build


# ---- command line ----------------------------------------------------------

def test_cli_refuses_the_wrong_build(tmp_path):
    vcf = _vcf(tmp_path / "a.vcf", ["17\t7675088\t.\tC\tT\t.\tPASS\t."], "##reference=GRCh37\n")
    done = _cli("--input", vcf, "--output", tmp_path / "out")
    assert done.returncode == 1 and "--assembly GRCh37" in done.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("text", ["", "rs123\t1\t100\tAG\n", "##fileformat=VCFv4.2\n1\t100\t.\tA\tG\n",
                                  f"{COLUMNS}\n1\tx\t.\tA\tG\t.\t.\t.\n", f"{COLUMNS}\n1 100 . A G . . .\n"])
def test_cli_rejects_what_is_not_a_vcf(tmp_path, text):
    bad = tmp_path / "bad.vcf"
    bad.write_text(text)
    done = _cli("--input", bad, "--output", tmp_path / "out")
    assert done.returncode == 1 and done.stderr.startswith("ERROR") and "Traceback" not in done.stderr
    assert not (tmp_path / "out").exists()


def _saved_vep(tmp_path, **over):
    entry = {
        "input": "10 87933147 87933147 C/T 1", "assembly_name": "GRCh38", "most_severe_consequence": "stop_gained",
        "transcript_consequences": [{"gene_symbol": "PTEN", "transcript_id": "ENST00000371953.8", "exon": "5/9",
                                     "mane_select": "NM_000314.8", "impact": "HIGH", "cadd_phred": 42,
                                     "consequence_terms": ["stop_gained"]}],
        "colocated_variants": [{"id": "rs121909224", "allele_string": "C/A/G/T", "clin_sig_allele": "T:pathogenic",
                                "frequencies": {"T": {"gnomade": 0.0000119339}}}], **over}
    path = tmp_path / "vep.json"
    path.write_text(json.dumps([entry]))
    return path


def test_saved_vep_run_end_to_end(tmp_path):
    """PTEN c.388C>T: PVS1 (exon 5 of 9) + PM2 (AF 1.2e-5) is Likely Pathogenic by Table 5.

    PP5 stays off because VEP gives no review stars, so the report must say ClinVar's status is unknown.
    """
    vcf = _vcf(tmp_path / "a.vcf", [
        "chr10\t87933147\t.\tC\tT\t.\tLowQual\t.\tGT\t0/1\t0/0", "chr10\t87933200\t.\tC\t<DEL>,*\t.\tPASS\t.\tGT\t0/1\t0/0",
        "chr10\t87933300\t.\tG\tA\t.\tPASS\t.\tGT\t0/1\t0/0"], columns=COLUMNS + "\tFORMAT\tS1\tS2")
    out = tmp_path / "out"
    done = _cli("--input", vcf, "--vep-json", _saved_vep(tmp_path), "--output", out, "--genes", "pten,BRCA1")
    assert done.returncode == 0, done.stderr
    result = json.loads((out / "result.json").read_text())
    (pten,) = result["variants"]                                  # --genes ignores case
    assert (pten["classification"], pten["evidence_summary"]) == ("Likely Pathogenic", "PM2(M), PVS1(VS)")
    assert pten["sf_reportable"] is True and pten["clinvar_review_stars"] is None
    assert len(result["not_classified"]) == 2 and result["mode"] == "saved-vep"
    report = (out / "report.md").read_text()
    for said in ("LowQual", "2 samples", "<DEL>", "fell in: BRCA1", "stars: not supplied"):
        assert said in report, said
    assert "--vep-json" in (out / "reproducibility" / "commands.sh").read_text()


def test_saved_vep_problems_stop_the_run(tmp_path):
    vcf = _vcf(tmp_path / "a.vcf", ["10\t87933147\t.\tC\tT\t.\tPASS\t."])
    records = parse_vcf(vcf)
    with pytest.raises(ValueError, match="GRCh37"):
        annotate_variants_from_file(records, _saved_vep(tmp_path, assembly_name="GRCh37"))
    with pytest.raises(ValueError, match="no variant in the VCF matches"):
        annotate_variants_from_file(records, _saved_vep(tmp_path, input="1 1 1 A/T 1"))
    (tmp_path / "x.json").write_text("{oops")
    with pytest.raises(ValueError, match="neither"):
        annotate_variants_from_file(records, tmp_path / "x.json")
    # `vep --json` echoes the VCF line as "input"
    (ev,), _ = annotate_variants_from_file(records, _saved_vep(tmp_path, input="10\t87933147\t.\tC\tT\t.\tPASS\t."))
    assert ev.gene == "PTEN"


def test_report_shows_withheld_calls(tmp_path):
    vcf = _vcf(tmp_path / "a.vcf", ["10\t87933147\t.\tC\tT\t.\tPASS\t.\tGT\t0/0"], columns=COLUMNS + "\tFORMAT\tS1")
    out = tmp_path / "out"
    assert _cli("--input", vcf, "--vep-json", _saved_vep(tmp_path), "--output", out).returncode == 0
    report = (out / "report.md").read_text()
    assert "Withheld Calls" in report and "NOT_CARRIED" in report
    assert "## Actionable" not in report


def test_gzip_and_bcf_inputs(tmp_path):
    plain = _vcf(tmp_path / "a.vcf", ["10\t87933147\t.\tC\tT\t.\tPASS\t."], "##contig=<ID=10,length=133797422>\n")
    zipped = tmp_path / "a.vcf.gz"
    zipped.write_bytes(gzip.compress(plain.read_bytes()))
    assert parse_vcf(zipped) == parse_vcf(plain)
    pysam = pytest.importorskip("pysam")
    bcf = tmp_path / "a.bcf"
    with pysam.VariantFile(str(plain)) as src, pysam.VariantFile(str(bcf), "wb", header=src.header) as dst:
        for rec in src:
            dst.write(rec)
    assert [(r.chrom, r.pos, r.ref, r.alt) for r in parse_vcf(bcf)] == [("10", 87933147, "C", "T")]


# ---- demo panel ------------------------------------------------------------

def test_demo_panel_identities():
    """ClinVar/dbSNP identity of the entries that used to be wrong (MyVariant.info, 2026-12-23)."""
    records = {r.id + r.alt: r for r in parse_vcf(DEMO_VCF)}
    cache = load_demo_evidence_cache()
    for key, where, gene, change in [
        ("rs80357906TG", ("chr17", 43057062, "T", "TG"), "BRCA1", "c.5266dup"),
        ("rs5742904T", ("chr2", 21006288, "C", "T"), "APOB", "p.Arg3527Gln"),
        ("rs28934578T", ("chr17", 7675088, "C", "T"), "TP53", "p.Arg175His"),
        ("rs3918290T", ("chr1", 97450058, "C", "T"), "DPYD", "c.1905+1G>A"),
    ]:
        r = records[key]
        assert (r.chrom, r.pos, r.ref, r.alt) == where
        entry = cache[":".join(map(str, where))]
        assert entry["gene"] == gene and change in (entry["hgvsp"], entry["hgvsc"].split(":")[-1])


def test_demo_report_does_not_claim_a_live_vep_call(tmp_path):
    """The demo uses saved evidence. Its source table used to say "REST API"."""
    run = subprocess.run([sys.executable, str(SKILL_DIR / "clinical_variant_reporter.py"), "--demo", "--output", str(tmp_path)],
                         capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr
    assert "| Ensembl VEP | saved demo evidence, assembly GRCh38 |" in (tmp_path / "report.md").read_text()
