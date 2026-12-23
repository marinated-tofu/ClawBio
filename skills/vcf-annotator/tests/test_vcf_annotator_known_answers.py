"""Known answers for vcf-annotator.

Alleles, ClinVar terms and frequencies were read from Ensembl VEP REST and
MyVariant.info (GRCh38) on 2026-12-23. Region strings follow the Ensembl VEP
input format, where an insertion has end = start - 1.
"""
import csv
import io
import json
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))
import vcf_annotator as va  # noqa: E402

SCRIPT = Path(__file__).parent.parent / "vcf_annotator.py"
COLUMNS = "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO"


def var(chrom, pos, ref, alt, **extra):
    return {"chrom": chrom, "pos": str(pos), "id": "", "ref": ref, "alt": alt, **extra}


def entry(v, sig=None, freqs=None, transcripts=None, worst="missense_variant", **known):
    colocated = {"id": "rs1", **known}
    if sig is not None:
        colocated["clin_sig_allele"] = sig
    if freqs:
        colocated["frequencies"] = freqs
    return {"input": va.vep_region(v), "most_severe_consequence": worst, "colocated_variants": [colocated],
            "transcript_consequences": transcripts or [
                {"gene_symbol": "G", "consequence_terms": [worst], "impact": "MODERATE", "canonical": 1}]}


def vcf(tmp_path, *rows, header="##reference=GRCh38\n", sample=True):
    path = tmp_path / "in.vcf"
    path.write_text("##fileformat=VCFv4.2\n" + header + COLUMNS + ("\tFORMAT\tS1" if sample else "") + "\n"
                    + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    return path


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("v,expected", [
    (var("17", 7675088, "C", "T"), "17 7675088 7675088 C/T 1"),
    (var("13", 32340300, "GT", "G"), "13 32340301 32340301 T/- 1"),        # BRCA2 c.5946del
    (var("17", 43057062, "T", "TG"), "17 43057063 43057062 -/G 1"),        # BRCA1 c.5266dup
    (var("7", 117559590, "ATCT", "A"), "7 117559591 117559593 TCT/- 1"),   # CFTR p.Phe508del
    (var("M", 3243, "A", "G"), "MT 3243 3243 A/G 1"),
])
def test_region_strings(v, expected):
    """Indels used to be sent as `7:g.117559590ATCT>A`, which is not valid HGVS, so they came back 'Unknown'."""
    assert va.vep_region(v) == expected


@given(st.text("ACGT", min_size=5, max_size=12), st.integers(0, 4), st.text("ACGT", min_size=1, max_size=4), st.text("ACGT", min_size=1, max_size=4))
def test_trimming_keeps_the_resulting_sequence(genome, start, ref, alt):
    genome = genome[:start] + ref + genome[start:]
    pos, r, a = va.minimal_alleles(start + 1, ref, alt)
    assert genome[:pos - 1] + a + genome[pos - 1 + len(r):] == genome[:start] + alt + genome[start + len(ref):]


def test_every_alt_of_a_multiallelic_row_is_read(tmp_path):
    rows = va.parse_vcf(vcf(tmp_path, ("chr13", 32398437, ".", "C", "A,T", ".", "PASS", ".", "GT", "0/2")))
    assert [(r["chrom"], r["alt"]) for r in rows] == [("13", "A"), ("13", "T")]


@pytest.mark.parametrize("alt,expected", [("A", "Pathogenic"), ("T", "Benign")])
def test_clinvar_is_for_the_exact_allele(alt, expected):
    """BRCA2 13:32398437 C>A is pathogenic (ClinVar 267177) and C>T benign (52917)."""
    v = var("13", 32398437, "C", alt)
    row = va.annotation_from_vep(v, entry(v, "A:pathogenic;G:pathogenic;T:benign", clin_sig=["pathogenic", "benign"]))
    assert row["clinvar_significance"] == expected


def test_deletion_uses_veps_empty_allele_name():
    """VEP returned ':pathogenic' and frequency key '-' for rs80359550."""
    v = var("13", 32340300, "GT", "G")
    row = va.annotation_from_vep(v, entry(v, ":pathogenic", {"-": {"gnomade": 0.000291185, "gnomadg": 0.000170875}}))
    assert row["clinvar_significance"] == "Pathogenic" and row["gnomad_af"] == 0.000291185


def test_frequency_uses_exomes_and_genomes():
    """HFE p.Cys282Tyr: 0.0332 in exomes, 0.0373 in genomes. Populations are never the overall value."""
    v = var("6", 26092913, "G", "A")
    row = va.annotation_from_vep(v, entry(v, freqs={"A": {"gnomade": 0.0332118, "gnomadg": 0.0373216, "gnomadg_afr": 0.0}}))
    assert (row["gnomad_af"], row["gnomad_af_afr"], row["gnomad_af_eur"]) == (0.0373216, 0.0, None)


@pytest.mark.parametrize("terms,expected", [
    ("Pathogenic", True), ("Pathogenic; likely pathogenic", True), ("Pathogenic/Likely pathogenic", True),
    ("Pathogenic/Pathogenic, low penetrance", True),
    ("Conflicting classifications of pathogenicity", False),  # MTHFR rs1801133, APOE rs429358
    ("Protective; likely benign; drug response; pathogenic; benign", False),  # VKORC1 rs9923231 T, from Ensembl
    ("Benign", False), ("Not in ClinVar", False), ("Not annotated", False), ("Uncertain significance", False),
])
def test_what_counts_as_pathogenic(terms, expected):
    """'Conflicting classifications of pathogenicity' used to count, because it contains 'pathogenic'."""
    assert va.is_pathogenic({"clinvar_significance": terms}) is expected


def test_mane_transcript_is_reported_and_a_worse_one_is_named():
    v = var("1", 100, "A", "G")
    row = va.annotation_from_vep(v, entry(v, worst="stop_gained", transcripts=[
        {"gene_symbol": "MINOR", "consequence_terms": ["stop_gained"], "impact": "HIGH"},
        {"gene_symbol": "MAIN", "consequence_terms": ["synonymous_variant"], "impact": "LOW", "mane_select": "NM_1.1", "canonical": 1},
    ]))
    assert (row["gene"], row["impact"], row["worst_consequence_any_transcript"]) == ("MAIN", "LOW", "stop_gained")


@pytest.mark.parametrize("gt,index,expected", [
    ("0/1", 1, "het"), ("1|1", 1, "hom"), ("0/0", 1, "not_carried"), ("0/2", 1, "not_carried"), ("1/2", 2, "het"),
    ("1", 1, "hemi"), ("./.", 1, "no_call"), ("./1", 1, "no_call"),
])
def test_zygosity(gt, index, expected):
    assert va.zygosity(gt, index) == expected


# --- network -----------------------------------------------------------------

class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_one_malformed_variant_does_not_lose_the_others(monkeypatch):
    """VEP answers HTTP 400 for the whole request when one variant is malformed."""
    variants = [var("1", p, "A", "G") for p in range(1, 9)]
    bad = va.vep_region(variants[5])

    def fake(request, timeout):
        regions = json.loads(request.data)["variants"]
        if bad in regions:
            raise urllib.error.HTTPError(request.full_url, 400, "Bad Request", {}, None)
        return Reply(json.dumps([entry(v) for v in variants if va.vep_region(v) in regions]).encode())

    monkeypatch.setattr(va.urllib.request, "urlopen", fake)
    rows = va.annotate_variants(variants)
    assert [r["pos"] for r in rows if r["status"] != "ok"] == ["6"]


def test_reply_is_matched_by_variant_not_by_order():
    a, b = var("1", 10, "A", "G"), var("17", 7675088, "C", "T")
    rows = {r["pos"]: r for r in va.annotate_variants([a, b], saved=[entry(b, "T:pathogenic")])}
    assert rows["7675088"]["clinvar_significance"] == "Pathogenic"
    assert rows["10"]["clinvar_significance"] == "Not annotated"


def test_grch37_goes_to_the_grch37_server(monkeypatch):
    urls = []

    def fake(request, timeout):
        urls.append(request.full_url)
        return Reply(b"[]")

    monkeypatch.setattr(va.urllib.request, "urlopen", fake)
    va.annotate_variants([var("1", 1, "A", "G")], "GRCh37")
    assert urls[0].startswith("https://grch37.rest.ensembl.org/vep/")


def test_unreachable_source_is_an_error_not_a_clean_report(tmp_path, monkeypatch, capsys):
    """A failed lookup used to print 'Not found', 'Pathogenic: 0' and exit 0."""
    def fake(request, timeout):
        raise urllib.error.URLError("no network")

    monkeypatch.setattr(va.urllib.request, "urlopen", fake)
    path = vcf(tmp_path, ("17", 7675088, "rs28934578", "C", "T", ".", "PASS", ".", "GT", "0/1"))
    monkeypatch.setattr(sys, "argv", ["x", "--input", str(path), "--output", str(tmp_path / "o")])
    with pytest.raises(SystemExit) as exc:
        va.main()
    assert exc.value.code == 1 and "could not be reached" in capsys.readouterr().err
    assert not (tmp_path / "o").exists()


# --- command line ------------------------------------------------------------

@pytest.fixture
def saved(tmp_path):
    a, t = var("13", 32398437, "C", "A"), var("13", 32398437, "C", "T")
    sig = "A:pathogenic;T:benign"
    path = tmp_path / "vep.json"
    path.write_text(json.dumps([
        entry(a, sig, worst="stop_gained", transcripts=[{"gene_symbol": "BRCA2", "consequence_terms": ["stop_gained"], "impact": "HIGH"}]),
        entry(t, sig, {"T": {"gnomadg": 0.000394337}}, worst="synonymous_variant",
              transcripts=[{"gene_symbol": "BRCA2", "consequence_terms": ["synonymous_variant"], "impact": "LOW"}])]))
    return path


SITE = ("13", 32398437, ".", "C", "A,T", ".", "PASS", ".", "GT")


@pytest.mark.parametrize("gt,pathogenic,first_alt", [("0/1", 1, "A"), ("0/2", 0, "T")])
def test_only_carried_alleles_are_counted(tmp_path, saved, gt, pathogenic, first_alt):
    p = cli("--input", vcf(tmp_path, (*SITE, gt)), "--vep-json", saved, "--output", tmp_path / "o")
    assert p.returncode == 0, p.stderr
    assert json.loads((tmp_path / "o/result.json").read_text())["summary"]["clinvar_pathogenic"] == pathogenic
    rows = list(csv.DictReader((tmp_path / "o/tables/variants.csv").open()))
    assert rows[0]["alt"] == first_alt and rows[1]["zygosity"] == "not_carried"


def test_partial_annotation_filter_and_symbolic_alleles_are_announced(tmp_path, saved):
    path = vcf(tmp_path, (*SITE[:6], "LowQual", *SITE[7:], "0/1"), ("2", 50, ".", "A", "<DEL>", ".", "PASS", ".", "GT", "0/1"))
    p = cli("--input", path, "--vep-json", saved, "--output", tmp_path / "o")
    report = (tmp_path / "o/report.md").read_text()
    assert p.returncode == 0, p.stderr
    assert "Incomplete: 1 of 3" in report and "failed the VCF FILTER" in report and "symbolic" in report


@pytest.mark.parametrize("header", ["##reference=file:///hg19.fa\n", "##contig=<ID=chr13,length=115169878>\n"])
def test_wrong_build_is_refused(tmp_path, saved, header):
    p = cli("--input", vcf(tmp_path, (*SITE, "0/1"), header=header), "--vep-json", saved, "--output", tmp_path / "o")
    assert p.returncode == 1 and "GRCh37" in p.stderr and not (tmp_path / "o").exists()


@pytest.mark.parametrize("text", ["nope", "[]", '[{"gene": 1}]', '[{"input": "1 1 1 A/G 1", "assembly_name": "GRCh37"}]'])
def test_unusable_saved_result_is_refused(tmp_path, text):
    (tmp_path / "v.json").write_text(text)
    p = cli("--input", vcf(tmp_path, (*SITE, "0/1")), "--vep-json", tmp_path / "v.json", "--output", tmp_path / "o")
    assert p.returncode == 1 and "Traceback" not in p.stderr


def test_demo_records_match_the_databases():
    """rs80359550 is BRCA2 c.5946del at 13:32340300, and p.Phe508del keeps the reading frame (ClinVar 9325, 7105).
    The demo had BRCA2 13:32316461 C>T named c.9976A>T, and called the CFTR deletion a frameshift."""
    rows = {v["id"]: v for v in va.DEMO_ANNOTATIONS}
    brca2, cftr = rows["rs80359550"], rows["rs113993960"]
    assert (brca2["pos"], brca2["ref"], brca2["alt"], brca2["consequence"]) == ("32340300", "GT", "G", "frameshift_variant")
    assert (cftr["pos"], cftr["ref"], cftr["alt"], cftr["consequence"], cftr["impact"]) == (
        "117559590", "ATCT", "A", "inframe_deletion", "MODERATE")
    assert sum(map(va.is_pathogenic, rows.values())) == 3


def test_demo_writes_the_promised_files(tmp_path):
    assert cli("--demo", "--output", tmp_path / "o").returncode == 0
    for name in ("report.md", "results.json", "result.json", "tables/variants.csv", "reproducibility/commands.sh",
                 "reproducibility/environment.yml", "reproducibility/checksums.sha256"):
        assert (tmp_path / "o" / name).stat().st_size > 0, name
