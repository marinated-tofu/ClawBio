"""Known-answer tests for cnv-acmg-classifier.

Expected values come from outside this repository:

* **Riggs et al. 2020**, *Genet Med* 22:245-257 (PMID 31690835), "Technical
  standards for the interpretation and reporting of constitutional
  copy-number variants" - the point values of each evidence category, the
  gene-count tiers, and the five-tier score thresholds.
* The **ClinGen Dosage Sensitivity Map** (https://dosage.clinicalgenome.org/),
  whose haploinsufficiency and triplosensitivity scores are published on a
  fixed scale: 0 no evidence, 1 little evidence, 2 some evidence, 3 sufficient
  evidence for dosage pathogenicity, 30 gene associated with autosomal
  recessive phenotype, 40 dosage sensitivity unlikely. Only a score of 3 marks
  an established dosage-sensitive gene or region; 30 and 40 are explicitly not
  evidence that a single-copy change is pathogenic.
* Coordinates in the fixtures are GRCh38 (TP53 chr17:7,668,421-7,687,550,
  minus strand), used only so the geometry is realistic; no test depends on
  them being exact.
"""

import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "cnv_acmg_classifier.py"


def load_module():
    spec = importlib.util.spec_from_file_location("cnv_acmg_classifier_ka", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_module()


def dosage(name, chrom, start, end, hi_score=0, ts_score=0, benign=False,
           element_type="gene", strand="+", cds_start=None, cds_end=None):
    return {"chrom": chrom, "start": start, "end": end, "name": name,
            "hi_score": hi_score, "ts_score": ts_score, "benign": benign,
            "element_type": element_type, "strand": strand,
            "cds_start": cds_start, "cds_end": cds_end}


def cnv(**kw):
    base = {"cnv_id": "test", "chrom": "1", "start": 1000, "end": 2000, "type": "DEL",
            "inheritance": "unknown", "case_evidence_points": 0.0}
    base.update(kw)
    return base


def codes(result):
    return [e["code"] for e in result["evidence"]]


# ── ClinGen dosage score semantics ────────────────────────────────────────────

# A gene whose whole span the deletion removes, scored on the real ClinGen scale.
GENE_SPAN = dict(chrom="1", start=1_000_000, end=1_050_000,
                 cds_start=1_001_000, cds_end=1_049_000)
WHOLE_GENE_DELETION = cnv(chrom="1", start=990_000, end=1_060_000, type="DEL")


@pytest.mark.parametrize("hi_score,meaning", [
    (40, "dosage sensitivity unlikely"),
    (30, "gene associated with autosomal recessive phenotype"),
    (2, "some evidence for dosage pathogenicity"),
    (1, "little evidence for dosage pathogenicity"),
    (0, "no evidence available"),
])
def test_only_clingen_score_3_is_an_established_haploinsufficient_gene(hi_score, meaning):
    """ClinGen Dosage Sensitivity Map score definitions: only 3 means sufficient
    evidence for dosage pathogenicity. 30 marks an autosomal recessive gene, for
    which losing one copy makes a carrier rather than an affected person, and 40
    means dosage sensitivity is unlikely. Riggs 2020 section 2A applies to an
    *established* haploinsufficient gene only, so none of these scores may earn
    its +1.00, and none may come out Pathogenic on Section 2 alone."""
    dosage_map = [dosage("DEMOGENE", hi_score=hi_score, **GENE_SPAN)]
    gene_model = [{"chrom": "1", "start": GENE_SPAN["start"], "end": GENE_SPAN["end"],
                   "gene": "DEMOGENE"}]
    result = MOD.score_cnv(WHOLE_GENE_DELETION, dosage_map, gene_model)
    assert "2A" not in codes(result), f"score {hi_score} ({meaning}) scored as established"
    assert result["classification"] == "Variant of uncertain significance"
    assert result["total_score"] == 0.0


def test_clingen_score_3_still_earns_2a():
    """The control for the test above: a score of 3 is sufficient evidence for
    dosage pathogenicity, so a complete deletion of the gene is Riggs 2020 2A,
    +1.00, Pathogenic."""
    dosage_map = [dosage("DEMOGENE", hi_score=3, **GENE_SPAN)]
    gene_model = [{"chrom": "1", "start": GENE_SPAN["start"], "end": GENE_SPAN["end"],
                   "gene": "DEMOGENE"}]
    result = MOD.score_cnv(WHOLE_GENE_DELETION, dosage_map, gene_model)
    assert "2A" in codes(result)
    assert result["total_score"] == 1.0
    assert result["classification"] == "Pathogenic"


@pytest.mark.parametrize("ts_score", [40, 30, 2, 1, 0])
def test_only_score_3_is_an_established_triplosensitive_region_for_gains(ts_score):
    """The same scale governs triplosensitivity. A duplication completely
    covering a region whose TS score is 40 ("dosage sensitivity unlikely") is
    not Riggs 2020 2A."""
    dosage_map = [dosage("DEMOREGION", chrom="2", start=5_000_000, end=5_500_000,
                         ts_score=ts_score, element_type="region")]
    result = MOD.score_cnv(
        cnv(chrom="2", start=4_900_000, end=5_600_000, type="DUP"), dosage_map, [])
    assert "2A" not in codes(result)
    assert result["classification"] != "Pathogenic"


def test_recessive_gene_deletion_is_not_reported_as_pathogenic_end_to_end(tmp_path):
    """End to end, with the ClinGen scale in the dosage map file: deleting both
    the whole span of an autosomal recessive gene (HI score 30) must not be
    reported Pathogenic. A heterozygous deletion of one copy of a recessive gene
    makes the patient a carrier (Riggs 2020 discusses this as a distinct
    reporting situation, not as evidence of dosage pathogenicity)."""
    cnvs = tmp_path / "calls.csv"
    cnvs.write_text(
        "cnv_id,chrom,start,end,type\n"
        "AR_DEL,chr1,990000,1060000,DEL\n"
    )
    dmap = tmp_path / "dosage.csv"
    dmap.write_text(
        "chrom,start,end,name,hi_score,ts_score,benign,element_type,strand,cds_start,cds_end\n"
        "chr1,1000000,1050000,RECESSIVEGENE,30,0,false,gene,+,1001000,1049000\n"
    )
    genes = tmp_path / "genes.csv"
    genes.write_text("chrom,start,end,gene\nchr1,1000000,1050000,RECESSIVEGENE\n")
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(cnvs), "--output", str(out),
         "--dosage-map", str(dmap), "--gene-model", str(genes)],
        capture_output=True, text=True, cwd=SKILL_DIR.parents[1])
    assert proc.returncode == 0, proc.stderr
    report = (out / "report.md").read_text()
    assert "Pathogenic" not in report.split("## Interpretation")[0].replace(
        "Likely pathogenic", "").replace("Pathogenic ≥", "")


# ── Riggs 2020 point values and thresholds ────────────────────────────────────


def test_riggs_five_tier_thresholds():
    """Riggs 2020, Table 'Suggested points-based scoring': Pathogenic at or above
    0.99, Likely pathogenic 0.90 to 0.98, VUS -0.89 to 0.89, Likely benign -0.90
    to -0.98, Benign at or below -0.99."""
    assert MOD.classify_score(0.99) == "Pathogenic"
    assert MOD.classify_score(0.98) == "Likely pathogenic"
    assert MOD.classify_score(0.90) == "Likely pathogenic"
    assert MOD.classify_score(0.89) == "Variant of uncertain significance"
    assert MOD.classify_score(-0.89) == "Variant of uncertain significance"
    assert MOD.classify_score(-0.90) == "Likely benign"
    assert MOD.classify_score(-0.98) == "Likely benign"
    assert MOD.classify_score(-0.99) == "Benign"


@pytest.mark.parametrize("n_genes,expected_code,expected_points", [
    (24, "3A", 0.0),
    (25, "3B", 0.45),
    (34, "3B", 0.45),
    (35, "3C", 0.90),
])
def test_loss_gene_count_tiers(n_genes, expected_code, expected_points):
    """Riggs 2020 Section 3 for losses: 0-24 genes 3A (0.00), 25-34 genes 3B
    (0.45), 35 or more genes 3C (0.90)."""
    assert MOD._gene_count_points("loss", n_genes) == (expected_code, expected_points)


@pytest.mark.parametrize("n_genes,expected_code,expected_points", [
    (34, "3A", 0.0),
    (35, "3B", 0.45),
    (49, "3B", 0.45),
    (50, "3C", 0.90),
])
def test_gain_gene_count_tiers(n_genes, expected_code, expected_points):
    """Riggs 2020 Section 3 for gains uses higher gene counts than losses: 0-34
    genes 3A, 35-49 3B, 50 or more 3C."""
    assert MOD._gene_count_points("gain", n_genes) == (expected_code, expected_points)


def test_complete_loss_inherited_from_unaffected_parent_is_vus():
    """Riggs 2020 worked logic: the sections are additive, so an established
    haploinsufficient gene fully deleted (2A, +1.00) and inherited from a
    clinically unaffected parent (5B, -0.30) sums to 0.70, a VUS. A framework
    that locked in Pathogenic at 2A would get this wrong."""
    dosage_map = [dosage("DEMOGENE", hi_score=3, **GENE_SPAN)]
    result = MOD.score_cnv(
        cnv(chrom="1", start=990_000, end=1_060_000, type="DEL", inheritance="inherited"),
        dosage_map, [])
    assert result["total_score"] == 0.70
    assert result["classification"] == "Variant of uncertain significance"


def test_complete_gain_de_novo_is_pathogenic():
    """2A (+1.00) plus de novo with both parents tested (5A, +0.45) is 1.45,
    above the 0.99 Pathogenic threshold. Riggs 2020 Sections 2 and 5."""
    dosage_map = [dosage("DEMOREGION", chrom="22", start=18_900_000, end=21_500_000,
                         ts_score=3, element_type="region")]
    result = MOD.score_cnv(
        cnv(chrom="22", start=18_800_000, end=21_600_000, type="DUP", inheritance="de_novo"),
        dosage_map, [])
    assert result["total_score"] == 1.45
    assert result["classification"] == "Pathogenic"


def test_contained_in_established_benign_region_is_benign():
    """Riggs 2020 2F: complete containment within an established benign region
    scores -1.00, which is at or below the -0.99 Benign threshold."""
    dosage_map = [dosage("BENIGN_REGION", chrom="1", start=152_000_000, end=152_100_000,
                         benign=True, element_type="region")]
    result = MOD.score_cnv(
        cnv(chrom="1", start=152_030_000, end=152_070_000, type="DEL"), dosage_map, [])
    assert "2F" in codes(result)
    assert result["classification"] == "Benign"


def test_no_functional_content_is_minus_060():
    """Riggs 2020 Section 1B: a CNV containing no protein-coding genes or other
    known functionally important elements scores -0.60."""
    result = MOD.score_cnv(cnv(chrom="9", start=1_000, end=2_000, type="DEL"), [], [])
    assert codes(result) == ["1B"]
    assert result["total_score"] == -0.60


# ── values that must not become a confident classification ────────────────────


@pytest.mark.parametrize("bad", ["nan", "NaN", "inf", "-inf"])
def test_non_finite_case_evidence_is_refused(tmp_path, bad):
    """A non-finite number in `case_evidence_points` is not evidence. It used to
    pass the Section 4 clamp as `max(-0.9, min(0.9, nan))`, which Python
    evaluates to +0.90 - the maximum possible curated evidence in favour of
    pathogenicity - so a row with no usable evidence scored as the best-evidenced
    row in the file. The run must stop and name the row instead. (Riggs 2020
    Section 4 points are observations a curator counted; there is no reading of
    the standard under which NaN is 0.90.)"""
    path = tmp_path / "calls.csv"
    path.write_text(
        "cnv_id,chrom,start,end,type,case_evidence_points\n"
        f"BAD_ROW,chr1,1000,2000,DEL,{bad}\n"
    )
    with pytest.raises(ValueError) as excinfo:
        MOD.load_cnvs(path)
    assert "BAD_ROW" in str(excinfo.value)


def test_non_finite_score_is_never_classified():
    """classify_score compares with >=, and every comparison with NaN is false,
    so a NaN total fell through every tier and came out as Benign - the most
    reassuring of the five. No input may be classified from a score that is not
    a number."""
    with pytest.raises(ValueError):
        MOD.classify_score(float("nan"))


@settings(deadline=None, max_examples=80)
@given(
    score=st.floats(min_value=-3, max_value=3, allow_nan=False, allow_infinity=False),
    extra=st.floats(min_value=0, max_value=1.5, allow_nan=False, allow_infinity=False),
)
def test_more_positive_evidence_never_lowers_the_tier(score, extra):
    """Property from Riggs 2020's additive design: adding evidence towards
    pathogenicity can only move the classification towards Pathogenic, never
    away from it. The tiers are ordered, so the index of the tier must be
    monotone in the score."""
    order = ["Benign", "Likely benign", "Variant of uncertain significance",
             "Likely pathogenic", "Pathogenic"]
    assert order.index(MOD.classify_score(score + extra)) >= order.index(
        MOD.classify_score(score))


# ── what the report says it scored against ────────────────────────────────────


def test_run_on_user_calls_with_bundled_references_says_so(tmp_path):
    """Riggs 2020 Section 1B is an assertion of absence - "does NOT contain
    protein-coding or any known functionally important elements", -0.60 - and
    Section 2 depends on the dosage map holding every established gene. Neither
    can be supported by the bundled demonstration subset, which holds a handful
    of dosage regions and a few dozen genes. A run that falls back to it on real
    calls therefore has to name what it scored against, or the report reads as a
    complete ClinGen analysis of a genome it never looked at."""
    calls = tmp_path / "calls.csv"
    calls.write_text("cnv_id,chrom,start,end,type\nREAL_1,chr5,10000000,12000000,DEL\n")
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(calls), "--output", str(out)],
        capture_output=True, text=True, cwd=SKILL_DIR.parents[1])
    assert proc.returncode == 0, proc.stderr
    assert "WARNING" in proc.stderr
    report = (out / "report.md").read_text()
    assert "REFERENCE DATA WARNING" in report
    assert "curated_dosage_map.csv" in report and "curated_gene_model.csv" in report
    result = json.loads((out / "result.json").read_text())
    assert result["references"]["gene_model"]["bundled_demonstration_subset"] is True
    assert result["references"]["warning"]


def test_user_supplied_references_are_named_and_not_warned_about(tmp_path):
    """The converse: with both references supplied there is nothing to warn
    about, and the report still records which files were used, because a CNV
    classification is only as good as the dosage map behind it."""
    calls = tmp_path / "calls.csv"
    calls.write_text("cnv_id,chrom,start,end,type\nREAL_1,chr5,10000000,12000000,DEL\n")
    dmap = tmp_path / "my_dosage.csv"
    dmap.write_text(
        "chrom,start,end,name,hi_score,ts_score,benign,element_type,strand,cds_start,cds_end\n"
        "chr5,11000000,11500000,SOMEGENE,3,0,false,gene,+,11010000,11490000\n")
    genes = tmp_path / "my_genes.csv"
    genes.write_text("chrom,start,end,gene\nchr5,11000000,11500000,SOMEGENE\n")
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(calls), "--output", str(out),
         "--dosage-map", str(dmap), "--gene-model", str(genes)],
        capture_output=True, text=True, cwd=SKILL_DIR.parents[1])
    assert proc.returncode == 0, proc.stderr
    report = (out / "report.md").read_text()
    assert "REFERENCE DATA WARNING" not in report
    assert "my_dosage.csv" in report and "my_genes.csv" in report


# ── the scored call must not depend on the order of the reference files ───────


def _two_overlapping_hi_genes():
    """Two established HI genes that one deletion partially overlaps. The
    deletion removes coding sequence inside gene B entirely (an intragenic
    coding deletion, Riggs 2020 2E, +0.90) and clips only the 5' untranslated
    end of gene A (2C-2, 0.00)."""
    gene_a = dosage("GENE_A", chrom="1", start=1_000, end=2_000, hi_score=3,
                    strand="+", cds_start=1_500, cds_end=1_900)
    gene_b = dosage("GENE_B", chrom="1", start=500, end=1_200, hi_score=3,
                    strand="+", cds_start=600, cds_end=1_100)
    deletion = cnv(chrom="1", start=700, end=1_100, type="DEL")
    return gene_a, gene_b, deletion


def test_partial_call_does_not_depend_on_dosage_map_row_order():
    """The classification is a function of the variant and the evidence, not of
    the order rows happen to appear in a reference file. With two established HI
    genes partially overlapped, whichever is listed first used to be the only one
    scored, so the same deletion was 0.00 (VUS) or 0.90 (Likely pathogenic)
    depending on how the dosage map was sorted."""
    gene_a, gene_b, deletion = _two_overlapping_hi_genes()
    forward = MOD.score_cnv(deletion, [gene_a, gene_b], [])
    reverse = MOD.score_cnv(deletion, [gene_b, gene_a], [])
    assert forward["total_score"] == reverse["total_score"]
    assert forward["classification"] == reverse["classification"]


def test_strongest_partial_evidence_is_the_one_scored():
    """Riggs 2020 scores the evidence the variant actually provides: an
    intragenic deletion removing coding sequence of an established HI gene is a
    predicted loss of function (2E, +0.90). The presence of a second gene that
    is only clipped in its untranslated end does not take that away."""
    gene_a, gene_b, deletion = _two_overlapping_hi_genes()
    result = MOD.score_cnv(deletion, [gene_a, gene_b], [])
    assert result["total_score"] == 0.90
    assert result["classification"] == "Likely pathogenic"
    assert "GENE_B" in " ".join(e["detail"] for e in result["evidence"])


@settings(deadline=None, max_examples=50)
@given(order=st.permutations([0, 1, 2]))
def test_score_is_independent_of_reference_row_order(order):
    """Property: permuting the dosage map rows never changes the score."""
    rows = [
        dosage("G1", chrom="1", start=1_000, end=2_000, hi_score=3, cds_start=1_500,
               cds_end=1_900),
        dosage("G2", chrom="1", start=500, end=1_200, hi_score=3, cds_start=600,
               cds_end=1_100),
        dosage("G3", chrom="1", start=1_800, end=3_000, hi_score=40, cds_start=1_850,
               cds_end=2_900),
    ]
    deletion = cnv(chrom="1", start=700, end=1_100, type="DEL")
    baseline = MOD.score_cnv(deletion, rows, [])["total_score"]
    assert MOD.score_cnv(deletion, [rows[i] for i in order], [])["total_score"] == baseline


def test_vcf_without_end_names_the_record_by_position(tmp_path):
    """VCF 4.2 spells a missing ID as ".", so an error that falls back to the ID
    named no record: every bad line read "VCF record . has no END". A symbolic
    structural-variant record needs END in INFO to have a size at all (VCF 4.2
    section 5.4), so the message has to say which line to fix."""
    path = tmp_path / "sv.vcf"
    path.write_text(
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
        "chr7\t117500000\t.\tN\t<DEL>\t50\tPASS\tSVTYPE=DEL\n"
    )
    with pytest.raises(ValueError) as excinfo:
        MOD.load_cnvs(path)
    assert "chr7:117500000" in str(excinfo.value)
