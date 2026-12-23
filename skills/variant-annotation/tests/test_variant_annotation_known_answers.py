"""Known answers for variant-annotation.

Alleles, ClinVar terms and frequencies were read from Ensembl VEP REST and
MyVariant.info (GRCh38) on 2026-12-23. Region strings follow the Ensembl VEP
"default" input format, where an insertion has end = start - 1.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests
from hypothesis import given
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
for folder in (SKILL_DIR, SKILL_DIR.parents[1]):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import variant_annotation as va  # noqa: E402

pytest.importorskip("pysam")
SCRIPT = SKILL_DIR / "variant_annotation.py"
HEADER = "##fileformat=VCFv4.2\n{ref}##contig=<ID={contig}>\n##FILTER=<ID=LowQual,Description=\"x\">\n" \
         "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">\n" \
         "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"


def rec(chrom, pos, ref, alt, zyg="het", **extra):
    return {"input_id": f"{chrom}-{pos}-{alt}", "chrom": chrom, "pos": pos, "ref": ref, "alt": alt,
            "genotype": "x", "zygosity": zyg, "filter": ["PASS"], **extra}


def entry(record, sig="", freqs=None, consequence="missense_variant", impact="MODERATE", **colocated):
    _, _, alt = va.minimal_alleles(record["pos"], record["ref"], record["alt"])
    cv = {"id": "rs1", "allele_string": f"{record['ref']}/{record['alt']}", **colocated}
    if sig:
        cv["clin_sig_allele"] = sig
    if freqs:
        cv["frequencies"] = freqs
    return {"input": va.build_vep_variant_string(record), "most_severe_consequence": consequence,
            "transcript_consequences": [{"gene_symbol": "G", "consequence_terms": [consequence], "impact": impact}],
            "colocated_variants": [cv]}


class Fake:
    def __init__(self, entries):
        self.entries = entries

    def annotate_batch(self, strings, assembly="GRCh38"):
        return self.entries


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=120)


def write_vcf(tmp_path, *rows, ref="##reference=GRCh38\n", contig="13"):
    path = tmp_path / "in.vcf"
    path.write_text(HEADER.format(ref=ref, contig=contig) + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    return path


# --- which allele is asked about ---------------------------------------------

@pytest.mark.parametrize("chrom,pos,ref,alt,expected", [
    ("17", 7675088, "C", "T", "17 7675088 7675088 C/T +"),
    ("chr13", 32340300, "GT", "G", "13 32340301 32340301 T/- +"),          # BRCA2 c.5946del
    ("17", 43057062, "T", "TG", "17 43057063 43057062 -/G +"),             # BRCA1 c.5266dup
    ("7", 117559590, "ATCT", "A", "7 117559591 117559593 TCT/- +"),        # CFTR p.Phe508del
    ("1", 100, "CTT", "CT", "1 101 101 T/- +"),                            # padded, from a multi-allelic row
    ("chrM", 3243, "A", "G", "MT 3243 3243 A/G +"),
])
def test_vep_region_string(chrom, pos, ref, alt, expected):
    """Indels used to be sent as `pos pos REF/ALT`, which names one base for a longer REF."""
    assert va.build_vep_variant_string(rec(chrom, pos, ref, alt)) == expected


@given(st.text("ACGT", min_size=5, max_size=12), st.integers(0, 4), st.text("ACGT", min_size=1, max_size=4), st.text("ACGT", min_size=1, max_size=4))
def test_trimming_never_changes_the_resulting_sequence(genome, start, ref, alt):
    genome = genome[:start] + ref + genome[start:]
    pos, r, a = va.minimal_alleles(start + 1, ref, alt)
    assert genome[pos - 1:pos - 1 + len(r)] == r
    assert genome[:pos - 1] + a + genome[pos - 1 + len(r):] == genome[:start] + alt + genome[start + len(ref):]


# --- which answer belongs to which variant -----------------------------------

def test_answers_are_matched_by_input_not_by_order():
    """VEP can leave a variant out. By list position, the next variant's ClinVar call moved onto it."""
    a, b = rec("1", 10, "A", "G"), rec("17", 7675088, "C", "T")
    rows, failures, _ = va.annotate_variants([a, b], Fake([entry(b, "T:pathogenic")]))
    assert [r["vep_status"] for r in rows] == ["missing", "ok"]
    assert rows[0]["clinvar_significance"] == "" and rows[1]["clinically_relevant"] is True
    assert len(failures) == 1


def test_clinvar_terms_belong_to_the_exact_allele():
    """BRCA2 13:32398437: C>A is pathogenic (ClinVar 267177), C>T is benign (52917)."""
    sig = "A:pathogenic;G:pathogenic;T:benign"
    for alt, expected in (("A", "pathogenic"), ("G", "pathogenic"), ("T", "benign")):
        r = rec("13", 32398437, "C", alt)
        assert va.normalize_annotation(r, entry(r, sig, clin_sig=["pathogenic", "benign"]))["clinvar_significance"] == expected


def test_deletion_uses_veps_empty_allele_name():
    """VEP returned ':pathogenic' and frequency key '-' for rs80359550 (BRCA2 c.5946del)."""
    r = rec("13", 32340300, "GT", "G")
    row = va.normalize_annotation(r, entry(r, ":pathogenic", {"-": {"gnomade": 0.000291185, "gnomade_asj": 0.00577}}))
    assert row["gnomad_af"] == pytest.approx(0.000291185) and row["clinically_relevant"] is True


def test_site_level_clinvar_is_not_borrowed_when_alleles_are_mixed():
    r = rec("13", 32398437, "C", "T")
    row = va.normalize_annotation(r, entry(r, clin_sig=["pathogenic", "benign"], allele_string="C/A/G/T"))
    assert row["clinvar_significance"] == "" and "could not be tied" in row["warning"]


# --- how common --------------------------------------------------------------

def test_a_zero_in_one_population_does_not_make_an_allele_rare():
    """HFE p.Cys282Tyr: gnomAD exomes 0.0332, genomes 0.0373. The lowest population value used to be
    taken as 'gnomAD AF', so a common variant with one zero became a Tier 1 rare finding."""
    r = rec("6", 26092913, "G", "A")
    row = va.normalize_annotation(r, entry(r, "A:pathogenic", {"A": {"gnomade": 0.0332118, "gnomadg": 0.0373216, "gnomade_eas": 0.0}}))
    assert row["gnomad_af"] == pytest.approx(0.0373216)
    assert (row["is_rare"], row["clinically_relevant"], row["priority_bucket"]) == (False, False, "Tier 2")


def test_pathogenic_without_a_gnomad_record_is_flagged():
    """BRCA2 p.Tyr3308Ter (C>A) has no gnomAD record. It used to fall to Tier 4."""
    r = rec("13", 32398437, "C", "A")
    row = va.normalize_annotation(r, entry(r, "A:pathogenic", consequence="stop_gained", impact="HIGH"))
    assert (row["gnomad_af"], row["clinically_relevant"], row["priority_bucket"]) == (None, True, "Tier 1")


@pytest.mark.parametrize("terms,bucket", [
    # rs9923231 T, from Ensembl: one old "pathogenic" among benign and drug-response entries
    ("protective;likely_benign;uncertain_significance;drug_response;pathogenic;benign", "conflicting"),
    ("conflicting_classifications_of_pathogenicity", "conflicting"),
    ("pathogenic&likely_pathogenic", "pathogenic_or_likely_pathogenic"),
    ("pathogenic/pathogenic,_low_penetrance", "pathogenic_or_likely_pathogenic"),
    ("likely_benign;drug_response", "drug_response"),  # rs1142345 C, TPMT*3C
    ("benign/likely_benign", "benign_or_likely_benign"),
    ("uncertain_significance", "other_or_uncertain"),
    ("", "other_or_uncertain"),
])
def test_clinvar_buckets(terms, bucket):
    assert va.classify_clinvar_bucket(terms) == bucket


# --- who carries it ----------------------------------------------------------

@pytest.mark.parametrize("alleles,alt_index,expected", [
    ((0, 1), 1, "het"), ((1, 1), 1, "hom"), ((0, 0), 1, "not_carried"), ((1, 2), 2, "het"), ((0, 2), 1, "not_carried"),
    ((1,), 1, "hemi"), ((None, None), 1, "no_call"), ((None, 1), 1, "no_call"), (None, 1, ""),
])
def test_zygosity(alleles, alt_index, expected):
    assert va.zygosity_for(alleles, alt_index) == expected


@pytest.mark.parametrize("zyg", ["not_carried", "no_call"])
def test_a_variant_the_person_does_not_carry_is_never_a_finding(zyg):
    r = rec("17", 7675088, "C", "T", zyg)
    row = va.normalize_annotation(r, entry(r, "T:pathogenic"))
    assert row["clinically_relevant"] is False and row["priority_score"] == 0
    s = va.summarize_annotations([row])
    assert s["top_variants"] == [] and s["pathogenic"] == []


# --- failures ----------------------------------------------------------------

def test_one_refused_variant_does_not_lose_the_batch():
    """VEP answers HTTP 400 for the whole request when one variant is malformed."""
    records = [rec("1", p, "A", "G") for p in range(1, 9)]
    bad = va.build_vep_variant_string(records[5])

    class Picky:
        def annotate_batch(self, strings, assembly="GRCh38"):
            if bad in strings:
                raise requests.HTTPError("400 Bad Request", response=SimpleNamespace(status_code=400))
            return [entry(r) for r in records if va.build_vep_variant_string(r) in strings]

    rows, failures, meta = va.annotate_variants(records, Picky())
    assert [r["vep_status"] for r in rows].count("ok") == 7
    assert [f["pos"] for f in failures] == [6] and meta["failed_batches"] == 1


def test_symbolic_alleles_are_listed_not_sent():
    sent = []

    class Recorder:
        def annotate_batch(self, strings, assembly="GRCh38"):
            sent.extend(strings)
            return []

    rows, _, _ = va.annotate_variants([rec("1", 5, "A", "<DEL>"), rec("1", 6, "A", "*")], Recorder())
    assert sent == [] and {r["vep_status"] for r in rows} == {"skipped"}


def test_grch37_goes_to_the_grch37_server(tmp_path):
    """The main Ensembl host serves GRCh38 and ignores an assembly parameter."""
    urls = []

    class Session:
        def post(self, url, **kwargs):
            urls.append(url)
            return SimpleNamespace(status_code=200, headers={}, json=lambda: [], raise_for_status=lambda: None)

    client = va.VEPClient(cache_dir=tmp_path, rate_interval=0)
    client.session = Session()
    client.annotate_batch(["1 1 1 A/G +"], assembly="GRCh37")
    client.annotate_batch(["1 1 1 A/G +"], assembly="GRCh38")
    assert urls == ["https://grch37.rest.ensembl.org/vep/homo_sapiens/region", "https://rest.ensembl.org/vep/homo_sapiens/region"]


# --- command line ------------------------------------------------------------

STOP = ("13", 32398437, "x", "C", "A,T", ".", "PASS", ".", "GT")


@pytest.fixture
def saved(tmp_path):
    rows = [rec("13", 32398437, "C", "A"), rec("13", 32398437, "C", "T")]
    path = tmp_path / "vep.json"
    sig = "A:pathogenic;T:benign"
    path.write_text(json.dumps([entry(rows[0], sig, consequence="stop_gained", impact="HIGH"),
                                entry(rows[1], sig, {"T": {"gnomadg": 0.000394337}}, "synonymous_variant", "LOW")]))
    return path


@pytest.mark.parametrize("gt,carried_alt,relevant", [("0/1", "A", 1), ("0/2", "T", 0), ("0/0", None, 0)])
def test_multiallelic_genotype_decides_the_finding(tmp_path, saved, gt, carried_alt, relevant):
    p = cli("--input", write_vcf(tmp_path, (*STOP, gt)), "--vep-json", saved, "--output", tmp_path / "o")
    assert p.returncode == 0, p.stderr
    result = json.loads((tmp_path / "o/result.json").read_text())
    assert result["summary"]["clinically_relevant_findings"] == relevant
    rows = list(csv.DictReader((tmp_path / "o/tables/annotated_variants.tsv").open(), delimiter="\t"))
    assert [r["alt"] for r in rows if r["zygosity"] == "het"] == ([carried_alt] if carried_alt else [])


def test_failed_filter_is_shown(tmp_path, saved):
    p = cli("--input", write_vcf(tmp_path, (*STOP[:6], "LowQual", *STOP[7:], "0/1")), "--vep-json", saved, "--output", tmp_path / "o")
    assert p.returncode == 0, p.stderr
    assert "failed the VCF FILTER" in (tmp_path / "o/report.md").read_text()


def test_partial_annotation_is_announced_first(tmp_path, saved):
    path = write_vcf(tmp_path, (*STOP, "0/1"), ("13", 32398500, "y", "G", "C", ".", "PASS", ".", "GT", "0/1"))
    p = cli("--input", path, "--vep-json", saved, "--output", tmp_path / "o")
    report = (tmp_path / "o/report.md").read_text()
    assert p.returncode == 0 and "Incomplete: 1 of 3 variants have no annotation" in report
    assert report.index("Incomplete") < report.index("## Overview")


@pytest.mark.parametrize("ref,contig", [("##reference=hg19\n", "13"), ("", "13,length=115169878")])
def test_wrong_build_is_refused(tmp_path, saved, ref, contig):
    p = cli("--input", write_vcf(tmp_path, (*STOP, "0/1"), ref=ref, contig=contig), "--vep-json", saved, "--output", tmp_path / "o")
    assert p.returncode == 1 and "GRCh37" in p.stderr and not (tmp_path / "o").exists()


def test_unknown_build_is_announced(tmp_path, saved):
    p = cli("--input", write_vcf(tmp_path, (*STOP, "0/1"), ref=""), "--vep-json", saved, "--output", tmp_path / "o")
    assert p.returncode == 0 and "does not name its genome build" in (tmp_path / "o/report.md").read_text()


def test_nothing_annotated_is_an_error_not_a_clean_report(tmp_path, saved):
    path = write_vcf(tmp_path, ("13", 32398500, "y", "G", "C", ".", "PASS", ".", "GT", "0/1"))
    p = cli("--input", path, "--vep-json", saved, "--output", tmp_path / "o")
    assert p.returncode == 1 and "no variant could be annotated" in p.stderr
    assert not (tmp_path / "o").exists()


@pytest.mark.parametrize("text", ["", "gene,score\nBRCA1,2\n"])
def test_non_vcf_input_fails_cleanly(tmp_path, text):
    (tmp_path / "x.vcf").write_text(text)
    p = cli("--input", tmp_path / "x.vcf", "--output", tmp_path / "o")
    assert p.returncode == 1 and "Traceback" not in p.stderr and not (tmp_path / "o").exists()


@pytest.mark.parametrize("text", ["not json", "[]", '[{"gene": "x"}]', '[{"input": "1 1 1 A/G +", "assembly_name": "GRCh37"}]'])
def test_unusable_saved_vep_result_is_refused(tmp_path, text):
    (tmp_path / "v.json").write_text(text)
    p = cli("--input", write_vcf(tmp_path, (*STOP, "0/1")), "--vep-json", tmp_path / "v.json", "--output", tmp_path / "o")
    assert p.returncode == 1 and "Traceback" not in p.stderr


def test_demo_runs_offline_with_real_alleles(tmp_path):
    """The demo needed the network and had ten wrong ALT alleles, such as F5 rs6025 as C>A (dbSNP: C>T)."""
    p = cli("--demo", "--output", tmp_path / "o")
    assert p.returncode == 0, p.stderr
    result = json.loads((tmp_path / "o/result.json").read_text())
    rows = {r["input_id"]: r for r in result["data"]["annotations"]}
    assert {i for i, r in rows.items() if r["clinically_relevant"]} == {"rs121909224", "rs80357906", "rs28934578", "rs4987049"}
    assert rows["rs113993960"]["consequence"] == "inframe_deletion"
    assert rows["rs7412"]["priority_bucket"] == "Not carried"
    alleles = {i: r["ref"] + ">" + r["alt"] for i, r in rows.items()}
    assert (alleles["rs6025"], alleles["rs1799853"], alleles["rs28929474"], alleles["rs1142345"]) == ("C>T", "C>T", "C>T", "T>C")
    for name in ("report.md", "tables/annotated_variants.tsv", "commands.sh", "reproducibility/commands.sh",
                 "reproducibility/environment.yml", "reproducibility/checksums.sha256"):
        assert (tmp_path / "o" / name).stat().st_size > 0, name
