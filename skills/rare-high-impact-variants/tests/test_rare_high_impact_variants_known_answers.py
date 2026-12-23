"""Known answers for rare-high-impact-variants, taken from outside the code.

Sources, read 2026-12-23:
[ENS] Ensembl consequence table (IMPACT per term),
      https://grch37.ensembl.org/info/genome/variation/prediction/predicted_data.html
[ANN] SnpEff ANN fields, https://pcingola.github.io/SnpEff/snpeff/inputoutput
[CSQ] VEP output formats, https://protists.ensembl.org/info/docs/tools/vep/vep_formats.html
[LOF] MacArthur et al. 2012, https://pmc.ncbi.nlm.nih.gov/articles/PMC3299548
[GT]  VCF specification: GT holds allele indexes, 0 for REF and n for the nth ALT
Real alleles: ClinVar and gnomAD through MyVariant.info (BRCA2 rs11571833 benign, AF 0.0066;
BRCA1 rs80357906 pathogenic).
"""
import gzip
import json
import subprocess
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

SCRIPT = Path(__file__).resolve().parents[1] / "rare_high_impact_variants.py"


def _load(path=SCRIPT, name="rhi_known"):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rhi = _load()
CSQ_HEADER = ('##INFO=<ID=CSQ,Number=.,Type=String,Description="Consequence annotations from Ensembl VEP. '
              'Format: Allele|Consequence|IMPACT|SYMBOL|Feature|gnomADe_AF|CLIN_SIG">')


def write_vcf(folder, rows, header=(), samples=("S1",), name="in.vcf"):
    columns = ["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO"]
    if samples:
        columns += ["FORMAT", *samples]
    path = folder / name
    path.write_text("\n".join(["##fileformat=VCFv4.2", *header, "\t".join(columns), *("\t".join(r) for r in rows)]) + "\n")
    return path


def row(info, gt="0/1", ref="C", alt="T", pos="100", filt="PASS", fmt="GT"):
    return ["1", pos, ".", ref, alt, ".", filt, info, *([fmt, gt] if gt is not None else [])]


def count(folder, rows, max_af=0.01, sample=None, **kw):
    return rhi.run_analysis(rhi.validate_input(write_vcf(folder, rows, **kw), sample), max_af)


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


# ── Consequence terms ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("term", ["transcript_ablation", "splice_acceptor_variant", "splice_donor_variant", "stop_gained",
                                  "frameshift_variant", "stop_lost", "start_lost"])
def test_terms_ensembl_rates_high_are_counted(term):
    """[ENS] IMPACT HIGH."""
    assert rhi._is_high_impact(term)


@pytest.mark.parametrize("term", ["splice_donor_5th_base_variant", "splice_donor_region_variant", "splice_region_variant",
                                  "stop_retained_variant", "start_retained_variant", "missense_variant", "inframe_deletion"])
def test_terms_ensembl_does_not_rate_high_are_not_counted(term):
    """[ENS] LOW or MODERATE. The first two contain the text "splice_donor"."""
    assert not rhi._is_high_impact(term)


def test_low_impact_splice_term_does_not_enter_the_count(tmp_path):
    """[ENS] splice_donor_5th_base_variant is LOW."""
    assert count(tmp_path, [row("MC=SO:0001787|splice_donor_5th_base_variant;AF_TGP=0.0001")])["rare_high_impact_count"] == 0


def test_joined_terms_are_read(tmp_path):
    """[ANN] `&` joins several effects of one annotation."""
    assert count(tmp_path, [row("Consequence=splice_region_variant&stop_gained;gnomAD_AF=0.0001")])["rare_high_impact_count"] == 1


def test_stop_lost_is_high_but_not_classic_loss_of_function(tmp_path):
    """[ENS] HIGH. [LOF] counts stop-gained, splice, frameshift and large deletions only."""
    r = count(tmp_path, [row("MC=SO:0001578|stop_lost;AF_TGP=0.0001"), row("MC=SO:0001587|nonsense;AF_TGP=0.0001", pos="200")])
    assert (r["rare_high_impact_count"], r["rare_classic_lof_count"]) == (2, 1)


# ── CSQ and ANN ───────────────────────────────────────────────────────────────

def test_vep_csq_is_read(tmp_path):
    """[CSQ] field order comes from the header; one entry per transcript, separated by commas."""
    info = "CSQ=T|missense_variant|MODERATE|GENEA|ENST1|0.0002|,T|stop_gained|HIGH|GENEA|ENST2|0.0002|pathogenic"
    f = count(tmp_path, [row(info)], header=[CSQ_HEADER])["findings"]
    assert [(x["gene"], x["consequence"], x["population_af"], x["transcripts"], x["clnsig"]) for x in f] == [
        ("GENEA", "stop_gained", 0.0002, "1/2", "pathogenic")]


def test_csq_belongs_to_its_own_allele(tmp_path):
    """[CSQ][GT] 0/2 carries the second ALT only, and that one is synonymous."""
    info = "CSQ=A|stop_gained|HIGH|BRCA2|E|0.0001|pathogenic,T|synonymous_variant|LOW|BRCA2|E|0.0004|benign"
    r = count(tmp_path, [row(info, "0/2", alt="A,T")], header=[CSQ_HEADER])
    assert (r["carried_variants"], r["high_impact_carried"]) == (1, 0)
    assert count(tmp_path, [row(info, "0/1", alt="A,T")], header=[CSQ_HEADER])["rare_high_impact_count"] == 1


def test_csq_deletion_allele_is_a_dash(tmp_path):
    """[CSQ] a missing side is written "-". Here GA>G on a two-ALT line, next to GA>GAA."""
    info = "CSQ=-|frameshift_variant|HIGH|G1|E|0.0001|,AA|intron_variant|MODIFIER|G1|E|0.1|"
    r = count(tmp_path, [row(info, "0/1", ref="GA", alt="G,GAA")], header=[CSQ_HEADER])
    assert [f["consequence"] for f in r["findings"]] == ["frameshift"]


def test_snpeff_ann_gene_and_effect(tmp_path):
    """[ANN] allele, effect, impact, gene name. The old code reported the allele letter as nothing at all."""
    r = count(tmp_path, [row("ANN=T|stop_gained|HIGH|GENEB|ENSG1|transcript|ENST1|protein_coding|1/5|c.1C>T|p.R1*;gnomAD_AF=0.0003")])
    assert [(f["gene"], f["consequence"]) for f in r["findings"]] == [("GENEB", "stop_gained")]


def test_csq_without_a_header_is_reported(tmp_path):
    r = count(tmp_path, [row("CSQ=T|stop_gained|HIGH|G|E|0.0001|")])
    assert r["status"] == "no_consequence_annotation" and any("no CSQ header" in n for n in r["notes"])


# ── Genotypes ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("gt,index,expected", [
    ("0/1", 1, "het"), ("1|1", 1, "hom"), ("1", 1, "hemi"), ("0", 1, "not_carried"), ("1/2", 1, "het"), ("1/2", 2, "het"),
    ("0/2", 1, "not_carried"), ("2/2", 2, "hom"), ("./1", 1, "partial"), ("./.", 1, "no_call"), ("0/.", 1, "no_call"),
    ("0/10", 1, "not_carried"), ("0/0/1", 1, "het")])
def test_zygosity(gt, index, expected):
    """[GT]"""
    assert rhi._zygosity(gt, index) == expected


@given(st.lists(st.integers(0, 12), min_size=1, max_size=4), st.integers(1, 12), st.sampled_from("/|"))
def test_carried_exactly_when_the_index_is_present(alleles, index, separator):
    """[GT]"""
    assert rhi._carries_alt(separator.join(map(str, alleles)), index) == (index in alleles)


def test_genotype_is_found_by_its_format_name(tmp_path):
    """[GT] FORMAT names the fields. DP before GT made every sample look like a carrier."""
    assert count(tmp_path, [row("MC=SO:0001587|nonsense;AF_TGP=0.0001", "30:0/0", fmt="DP:GT")])["carried_variants"] == 0


def test_no_genotype_is_not_called_carried(tmp_path):
    """A sites-only file says nothing about a person."""
    path = write_vcf(tmp_path, [row("MC=SO:0001587|nonsense;AF_TGP=0.0001", None)], samples=())
    out = tmp_path / "o"
    assert cli("--input", path, "--output", out).returncode == 0
    report = (out / "report.md").read_text()
    assert "1 rare high-impact variant in the file" in report and "no genotypes" in report and "| hom |" not in report


def test_uncalled_genotypes_are_counted_apart(tmp_path):
    r = count(tmp_path, [row("MC=SO:0001587|nonsense;AF_TGP=0.0001", "./.")])
    assert (r["carried_variants"], r["not_called"]) == (0, 1)


def test_sample_choice(tmp_path):
    rows = [[*row("MC=SO:0001587|nonsense;AF_TGP=0.0001", "0/0"), "0/1"]]
    kw = {"samples": ("MUM", "KID")}
    assert count(tmp_path, rows, **kw)["rare_high_impact_count"] == 0
    assert count(tmp_path, rows, sample="KID", **kw)["rare_high_impact_count"] == 1
    assert any("2 samples" in n for n in count(tmp_path, rows, **kw)["notes"])
    done = cli("--input", tmp_path / "in.vcf", "--output", tmp_path / "o", "--sample", "DAD")
    assert done.returncode == 1 and "MUM, KID" in done.stderr


# ── Frequencies ───────────────────────────────────────────────────────────────

def test_each_alt_gets_its_own_frequency(tmp_path):
    """One value per ALT, in order. "0.001,0.2" used to be unreadable, so the frequency was "unknown"."""
    info = "CSQ=A|stop_gained|HIGH|G|E||,T|stop_gained|HIGH|G|E||;gnomAD_AF=0.001,0.2"
    r = count(tmp_path, [row(info, "1/2", alt="A,T")], header=[CSQ_HEADER])
    assert [(f["locus"], f["population_af"]) for f in r["findings"]] == [("1:100 C>A", 0.001)]
    assert [(f["locus"], f["population_af"]) for f in r["common"]] == [("1:100 C>T", 0.2)]


@pytest.mark.parametrize("value", ["nan", "-0.1", "1.5", "inf", "abc"])
def test_impossible_frequencies_are_not_rare(tmp_path, value):
    """A frequency is between 0 and 1. -0.1 used to count as ultra-rare."""
    r = count(tmp_path, [row(f"MC=SO:0001587|nonsense;AF_TGP={value}")])
    assert (r["rare_high_impact_count"], r["high_impact_frequency_unknown"]) == (0, 1)
    assert any("Unusable frequency" in n for n in r["notes"])


def test_caller_af_is_not_a_population_frequency(tmp_path):
    """INFO AF from a caller is the frequency in the called samples."""
    r = count(tmp_path, [row("MC=SO:0001587|nonsense;AF=0.5")])
    assert (r["rare_high_impact_count"], r["high_impact_frequency_unknown"]) == (0, 1)
    assert any("`AF` is present but was not used" in n for n in r["notes"])


def test_highest_frequency_decides(tmp_path):
    """Rare in one panel and common in another is not rare."""
    r = count(tmp_path, [row("MC=SO:0001587|nonsense;AF_EXAC=0.0001;AF_grpmax=0.03")])
    assert [(f["population_af"], f["af_source"]) for f in r["common"]] == [(0.03, "AF_grpmax")]


@given(st.floats(0, 1), st.floats(0.0001, 1))
def test_every_high_impact_variant_lands_in_one_list(af, max_af):
    variant = {"chrom": "1", "pos": "1", "ref": "C", "alt": "T", "zygosity": "het", "filter": "", "rsid": "", "gene": "G",
               "consequence": "stop_gained", "clnsig": "", "clnsig_site_level": False, "pop_af": af, "af_source": "x",
               "problems": [], "unresolved": False, "transcripts": "", "loftee": ""}
    r = rhi.run_analysis({"variants": [variant]}, max_af)
    assert r["rare_high_impact_count"] == (af < max_af)
    assert r["rare_high_impact_count"] + r["high_impact_common"] == 1


@pytest.mark.parametrize("bad", ["0", "-1", "nan", "1.5"])
def test_threshold_must_be_a_frequency(tmp_path, bad):
    assert cli("--demo", "--output", tmp_path, "--max-af", bad).returncode == 2


# ── What is kept out of the count, and said ───────────────────────────────────

def test_multi_allelic_mc_is_not_assigned(tmp_path):
    """MC does not name an allele, so on a two-ALT line nobody can say which ALT is nonsense."""
    r = count(tmp_path, [row("MC=SO:0001587|nonsense,SO:0001819|synonymous_variant;AF_TGP=0.001,0.001", "0/2", alt="A,T")])
    assert (r["rare_high_impact_count"], len(r["unresolved"])) == (0, 1)
    assert any("bcftools norm" in n for n in r["notes"])


def test_failed_filter_is_listed_not_counted(tmp_path):
    """[LOF] 25% of candidate variants were sequencing or mapping errors."""
    r = count(tmp_path, [row("MC=SO:0001587|nonsense;AF_TGP=0.0001", filt="LowQual")])
    assert (r["rare_high_impact_count"], [f["filter"] for f in r["failed_filter"]]) == (0, ["LowQual"])


def test_benign_stop_is_counted_and_named(tmp_path):
    """BRCA2 p.Lys3326Ter: stop gained, gnomAD 0.0066, ClinVar benign."""
    r = count(tmp_path, [["13", "32398489", "rs11571833", "A", "T", ".", "PASS",
                          "MC=SO:0001587|nonsense;gnomAD_AF=0.0066;GENEINFO=BRCA2:675;CLNSIG=Benign", "GT", "0/1"]])
    assert r["rare_high_impact_count"] == 1
    assert any("benign in ClinVar: BRCA2 13:32398489 A>T" in n for n in r["notes"])


@pytest.mark.parametrize("text,expected", [("Benign/Likely_benign", True), ("Conflicting_classifications_of_pathogenicity", False),
                                           ("Pathogenic", False), ("Benign|Pathogenic", False), ("", False)])
def test_benign_terms(text, expected):
    assert rhi._is_benign(text) is expected


def test_repeated_line_counts_once(tmp_path):
    line = row("MC=SO:0001587|nonsense;AF_TGP=0.0001")
    assert count(tmp_path, [line, line])["rare_high_impact_count"] == 1


def test_frequency_unknown_variants_are_listed(tmp_path):
    """BRCA1 c.5266dup with no frequency must be visible, not only its gene."""
    out = tmp_path / "o"
    path = write_vcf(tmp_path, [["17", "43057062", "rs80357906", "T", "TG", ".", "PASS",
                                 "MC=SO:0001589|frameshift_variant;GENEINFO=BRCA1:672;CLNSIG=Pathogenic", "GT", "0/1"]])
    assert cli("--input", path, "--output", out).returncode == 0
    assert "| BRCA1 | 17:43057062 T>TG | frameshift | het | none | Pathogenic |" in (out / "report.md").read_text()
    assert "frequency_unknown" in (out / "tables" / "all_high_impact.csv").read_text()


# ── Files that cannot give a count ────────────────────────────────────────────

def test_unannotated_vcf_is_an_error_not_a_zero(tmp_path):
    """A raw caller VCF used to report 0 rare high-impact variants with exit 0."""
    out = tmp_path / "o"
    done = cli("--input", write_vcf(tmp_path, [row("DP=30;AF=0.5")]), "--output", out)
    assert done.returncode == 1 and "no carried variant has a consequence" in done.stderr
    assert not out.exists()


def test_not_a_vcf_gives_no_count(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text("not,a,valid,vcf\nprose\n")
    done = cli("--input", path, "--output", tmp_path / "o")
    report = (tmp_path / "o" / "report.md").read_text()
    assert done.returncode == 0 and "No count: no variant record could be read" in report and "## 0 rare" not in report


def test_gzip_crlf_and_plain_give_the_same_count(tmp_path):
    plain = write_vcf(tmp_path, [row("MC=SO:0001587|nonsense;AF_TGP=0.0001")])
    packed = tmp_path / "in.vcf.gz"
    packed.write_bytes(gzip.compress(plain.read_bytes().replace(b"\n", b"\r\n")))
    a, b = (rhi.run_analysis(rhi.validate_input(p))["findings"] for p in (plain, packed))
    assert a == b and len(a) == 1


def test_api_writes_the_same_files_as_the_command(tmp_path):
    api = _load(SCRIPT.with_name("api.py"), "rhi_api")
    path = write_vcf(tmp_path, [row("MC=SO:0001587|nonsense;AF_TGP=0.004")])
    assert api.run(str(path), str(tmp_path / "a"), max_af=0.001)["rare_high_impact_count"] == 0
    assert cli("--input", path, "--output", tmp_path / "b", "--max-af", "0.001").returncode == 0
    names = [sorted(str(p.relative_to(tmp_path / d)) for p in (tmp_path / d).rglob("*") if p.is_file()) for d in "ab"]
    assert names[0] == names[1]
    assert json.loads((tmp_path / "a/result.json").read_text()) == json.loads((tmp_path / "b/result.json").read_text())
    with pytest.raises(ValueError):
        api.run(str(write_vcf(tmp_path, [row("DP=3")], name="raw.vcf")), str(tmp_path / "c"))
