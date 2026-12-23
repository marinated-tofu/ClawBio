"""Known answers for clinical-variant-prioritizer.

Alleles, ClinVar classes and frequencies were read from MyVariant.info and Ensembl
(GRCh38) on 2026-12-23. Inheritance comes from the ACMG SF v3.2 table, MedlinePlus
Genetics and NCBI MedGen, as named in each panel entry.
"""
import csv
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))

# `api.py` is loaded by path under a unique name: the bare `from api import run` picked up
# whichever skill's own `api.py` reached sys.modules first, so collecting this skill beside
# clinical-trial-finder in one pytest process failed at import.
_spec = importlib.util.spec_from_file_location("clinical_variant_prioritizer_api", SKILL_DIR / "api.py")
_api = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _api
_spec.loader.exec_module(_api)
run = _api.run

from prioritize import COMPLEMENT, call_zygosity, is_palindromic, load_panel  # noqa: E402

SCRIPT = SKILL_DIR / "clinical_variant_prioritizer.py"
PANEL = load_panel(SKILL_DIR / "reference" / "clinical_panel.json")
SNVS = [e for e in PANEL if len(e["ref_allele"]) == len(e["alt_allele"]) == 1]


def finding(result, rsid):
    return next((f for f in result["findings"] if f["id"] == rsid), None)


def reason(result, rsid):
    return next(n["reason"] for n in result["summary"]["not_tested_loci"] if n["id"] == rsid)


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=60)


# --- the panel ---------------------------------------------------------------

def test_every_panel_entry_names_its_sources():
    for e in PANEL:
        assert re.fullmatch(r"rs\d+", e["rsid"]) and e["clinvar_id"] and e["source"] and e["inheritance_source"], e["id"]
        assert 0 < e["gnomad_af"] < 0.5
        if "note_het" in e and e["inheritance"] == "risk_factor":
            assert e["note_source"].startswith("https://medlineplus.gov/")


@pytest.mark.parametrize("rsid,gene,ref,alt,position", [
    ("rs80357906", "BRCA1", "T", "TG", 43057062),     # ClinVar 17677
    ("rs113993960", "CFTR", "ATCT", "A", 117559590),  # ClinVar 7105, p.Phe508del
    ("rs5742904", "APOB", "C", "T", 21006288),        # ClinVar 17890: APOB, not LDLR
    ("rs6025", "F5", "C", "T", 169549811),            # ClinVar 642
    ("rs334", "HBB", "T", "A", 5227002),              # ClinVar 446730
])
def test_panel_alleles_match_clinvar(rsid, gene, ref, alt, position):
    e = next(e for e in PANEL if e["id"] == rsid)
    assert (e["gene"], e["ref_allele"], e["alt_allele"], e["pos_grch38"]) == (gene, ref, alt, position)


def test_phe508del_is_an_in_frame_deletion():
    """Three bases are lost, so the reading frame is kept (ClinVar 7105)."""
    assert next(e for e in PANEL if e["id"] == "rs113993960")["consequence"] == "inframe_deletion"


# --- reading genotypes -------------------------------------------------------

@pytest.mark.parametrize("written", ["CT", "TC", "C/T", "C|T", "c/t", " CT ", "GA", "A/G"])
def test_factor_v_leiden_heterozygote_however_it_is_written(written):
    """Separators used to be dropped silently, so C/T read as 'not tested'."""
    assert finding(run({"rs6025": written}), "rs6025")["zygosity"] == "het"


@pytest.mark.parametrize("written,expected", [
    ("ATCT/A", "het"), ("A/A", "hom"), ("ATCT/ATCT", "ref"), ("DI", "het"), ("DD", "hom"), ("II", "ref"), ("I/D", "het"),
])
def test_cftr_deletion_calls(written, expected):
    """Arrays write deletions as D and I; a VCF writes full alleles. D is the changed copy here."""
    assert finding(run({"rs113993960": written}), "rs113993960")["zygosity"] == expected


def test_insertion_uses_i_as_the_changed_copy():
    """BRCA1 c.5266dup adds a base, so I is the pathogenic allele and DD is normal."""
    assert finding(run({"rs80357906": "DI"}), "rs80357906")["category"] == "actionable"
    assert finding(run({"rs80357906": "DD"}), "rs80357906")["category"] == "reference"


@pytest.mark.parametrize("written,why", [
    ("--", "no call"), ("00", "no call"), ("C-", "no call"), ("", "no call"), ("./.", "no call"),
    ("CCT", "not a readable"), ("0/1", "not a readable"), ("C", "not a readable"), ("CG", "do not match"),
])
def test_unusable_genotypes_are_listed_with_a_reason(written, why):
    r = run({"rs6025": written})
    assert finding(r, "rs6025") is None
    assert why in reason(r, "rs6025")


def test_a_third_allele_is_not_read_as_normal():
    """HBB 11:5227002 also has T>G (Hb G Makassar, ClinVar 15175). It is not HbS and not reference."""
    r = run({"rs334": "TG"})
    assert finding(r, "rs334") is None and "do not match" in reason(r, "rs334")


# --- strand ------------------------------------------------------------------

def test_minus_strand_file_does_not_turn_normal_hfe_into_two_copies():
    """HFE p.His63Asp is C>G, so normal C/C reads G/G on the minus strand, the same as two copies
    on the plus strand. rs6025 'GG' can only be minus-strand, so the call must be withheld."""
    r = run({"rs6025": "GG", "rs1799945": "GG"})
    assert finding(r, "rs1799945") is None
    assert "strand" in reason(r, "rs1799945")


def test_plus_strand_file_reads_palindromic_homozygotes():
    r = run({"rs6025": "CC", "rs334": "AA"})
    hbb = finding(r, "rs334")
    assert hbb["category"] == "affected" and hbb["notes"] == []


def test_palindromic_homozygote_alone_says_what_it_assumed():
    assert "plus strand" in finding(run({"rs334": "AA"}), "rs334")["notes"][0]


@given(st.sampled_from(SNVS), st.sampled_from([0, 1, 2]))
def test_zygosity_counts_alt_copies(entry, n):
    g = entry["alt_allele"] * n + entry["ref_allele"] * (2 - n)
    expected = ["ref", "het", "hom"][n]
    assert call_zygosity(g, entry["ref_allele"], entry["alt_allele"]) == expected
    assert call_zygosity("/".join(reversed(g)), entry["ref_allele"], entry["alt_allele"]) == expected
    if not is_palindromic(entry["ref_allele"], entry["alt_allele"]):
        assert call_zygosity("".join(COMPLEMENT[b] for b in g), entry["ref_allele"], entry["alt_allele"]) == expected


@settings(max_examples=200)
@given(st.dictionaries(st.sampled_from([e["id"] for e in PANEL] + ["rs1"]), st.text("ACGTDIN-/|.01", max_size=6)))
def test_every_panel_locus_is_accounted_for_exactly_once(genotypes):
    s = (r := run(genotypes))["summary"]
    ids = [f["id"] for f in r["findings"]] + [n["id"] for n in s["not_tested_loci"]]
    assert sorted(ids) == sorted(e["id"] for e in PANEL)
    assert s["loci_tested"] + s["not_tested"] == s["panel_size"]
    assert s["loci_carried"] == sum(s[k] for k in ("actionable", "affected", "carriers", "uncertain", "benign"))
    ranks = [f["priority"] for f in r["findings"]]
    assert ranks == sorted(ranks)


# --- what it means -----------------------------------------------------------

@pytest.mark.parametrize("rsid,genotype,category", [
    ("rs334", "TA", "carrier"),          # sickle cell trait: recessive (MedlinePlus)
    ("rs113993960", "DD", "affected"),   # cystic fibrosis: recessive (MedlinePlus)
    ("rs80338939", "DI", "carrier"),     # GJB2 c.35delG: autosomal recessive hearing loss 1A (ClinVar)
    ("rs34612342", "TC", "carrier"),     # MUTYH: recessive (ACMG SF v3.2)
    ("rs5742904", "CT", "actionable"),   # APOB: dominant (ACMG SF v3.2)
    ("rs28934578", "CT", "actionable"),  # TP53 p.Arg175His: dominant (ACMG SF v3.2)
    ("rs11571833", "AT", "benign"),      # BRCA2 p.Lys3326Ter: benign by expert panel despite the stop codon
    ("rs63750447", "TA", "benign"),      # MLH1 p.Val384Asp: benign by expert panel
    ("rs1801155", "TA", "uncertain"),    # APC p.Ile1307Lys: conflicting, risk factor
    ("rs1799945", "GG", "uncertain"),    # HFE p.His63Asp: conflicting
])
def test_category_follows_inheritance_and_clinvar(rsid, genotype, category):
    assert finding(run({rsid: genotype}), rsid)["category"] == category


def test_hfe_c282y_with_h63d_is_flagged():
    """Two different HFE variants, one copy each, is a known risk genotype: 3.5% of men diagnosed
    in the eMERGE study (PMC4596892). It used to be called two unrelated carrier results."""
    r = run({"rs1800562": "GA", "rs1799945": "CG"})
    assert r["summary"]["possible_compound_het_genes"] == ["HFE"]
    assert "compound" in r["headline"] and "No actionable" not in r["headline"]
    assert "3.5%" in finding(r, "rs1800562")["rationale"]


def test_mutyh_two_hits_flagged_but_one_hit_or_two_genes_not():
    assert run({"rs34612342": "TC", "rs36053993": "CT"})["summary"]["possible_compound_het_genes"] == ["MUTYH"]
    assert run({"rs34612342": "TC", "rs36053993": "CC"})["summary"]["possible_compound_het_genes"] == []
    assert run({"rs34612342": "TC", "rs334": "TA"})["summary"]["possible_compound_het_genes"] == []


def test_homozygous_c282y_is_a_risk_genotype_not_a_diagnosis():
    """24.4% of homozygous men and 14.0% of women had a diagnosis (PMC4596892)."""
    text = finding(run({"rs1800562": "AA"}), "rs1800562")["rationale"]
    assert "not a diagnosis" in text and "24.4%" in text and "14.0%" in text


def test_factor_v_leiden_risk_figures():
    """MedlinePlus: 1 in 1,000 a year at baseline, 3 to 8 with one copy, up to 80 with two; about 10% ever clot."""
    assert "3 to 8 in 1,000" in finding(run({"rs6025": "CT"}), "rs6025")["rationale"]
    assert "80 in 1,000" in finding(run({"rs6025": "TT"}), "rs6025")["rationale"]


def test_rare_array_calls_carry_the_false_positive_warning():
    """Weedon et al. 2021 (PMC7879796): 4.2% of array calls of pathogenic BRCA1/2 variants were real."""
    for kind in ("array", None):
        r = run({"rs80359550": "DI", "rs6025": "CT"}, {"input_type": kind})
        assert "4.2%" in finding(r, "rs80359550")["notes"][0]
        assert finding(r, "rs6025")["notes"] == []
    assert finding(run({"rs80359550": "GT/G"}, {"input_type": "sequencing"}), "rs80359550")["notes"] == []


def test_rarer_allele_ranks_first_within_a_category():
    """gnomAD: BRCA2 c.5946del 0.00029, factor V Leiden 0.017."""
    order = [f["id"] for f in run({"rs6025": "CT", "rs80359550": "DI"})["findings"]]
    assert order == ["rs80359550", "rs6025"]


def test_headline_never_reassures_on_an_empty_or_partial_screen():
    assert "not a clear result" in run({})["headline"]
    assert "1 of 22 panel loci tested" in run({"rs6025": "CC"})["headline"]


# --- custom panels -----------------------------------------------------------

@pytest.mark.parametrize("content,message", [
    ("[]", "non-empty"), ("{}", "non-empty"), ('[{"id": "x"}]', "entry 1: missing"),
])
def test_unusable_panel_is_refused(tmp_path, content, message):
    path = tmp_path / "panel.json"
    path.write_text(content)
    with pytest.raises(ValueError, match=message):
        run({}, {"panel_path": path})


def test_duplicate_panel_entry_is_refused(tmp_path):
    path = tmp_path / "panel.json"
    path.write_text(json.dumps([PANEL[0], PANEL[0]]))
    with pytest.raises(ValueError, match="listed twice"):
        load_panel(path)


# --- command line ------------------------------------------------------------

def test_demo_writes_every_promised_file(tmp_path):
    p = cli("--demo", "--output", tmp_path)
    assert p.returncode == 0, p.stderr
    for name in ("report.md", "result.json", "tables/findings.tsv", "tables/not_tested.tsv", "reproducibility/commands.sh",
                 "reproducibility/environment.yml", "reproducibility/checksums.sha256", "reproducibility/panel.sha256"):
        assert (tmp_path / name).stat().st_size > 0, name
    s = json.loads((tmp_path / "result.json").read_text())["summary"]
    assert (s["loci_tested"], s["not_tested"], s["actionable"], s["affected"], s["carriers"], s["uncertain"], s["benign"]) == (
        18, 4, 1, 0, 3, 1, 1)
    assert s["is_demo"] is True and s["possible_compound_het_genes"] == ["HFE"]
    rows = list(csv.DictReader((tmp_path / "tables/findings.tsv").open(), delimiter="\t"))
    assert rows[0]["gene"] == "F5" and len(rows) == 18


def _vcf(tmp_path, *rows):
    path = tmp_path / "s.vcf"
    path.write_text("##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
                    + "".join("\t".join(r) + "\n" for r in rows))
    return path


def test_vcf_indel_multiallelic_filter_and_joined_ids(tmp_path):
    path = _vcf(
        tmp_path,
        ("7", "117559590", "rs113993960", "ATCT", "A", ".", "PASS", ".", "GT", "0/1"),
        ("1", "169549811", "rs6025;rs999", "C", "G,T", ".", "PASS", ".", "GT", "0/2"),
        ("11", "5227002", "rs334", "T", "A", ".", "LowQual", ".", "GT", "1/1"),
    )
    p = cli("--input", path, "--output", tmp_path / "o")
    assert p.returncode == 0, p.stderr
    r = json.loads((tmp_path / "o/result.json").read_text())
    got = {f["id"]: (f["zygosity"], f["category"]) for f in r["data"]["findings"]}
    assert got == {"rs113993960": ("het", "carrier"), "rs6025": ("het", "actionable")}
    assert any("FILTER" in w for w in r["summary"]["warnings"])
    assert "may not have been read" in (tmp_path / "o/report.md").read_text()


@pytest.mark.parametrize("name,text", [
    ("empty.txt", ""),
    ("prose.txt", "hello there\n"),
    ("header_only.txt", "# rsid\tchromosome\tposition\tgenotype\n"),
    ("no_ids.vcf", "##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
                   "1\t169549811\t.\tC\tT\t.\tPASS\t.\tGT\t0/1\n"),
])
def test_unreadable_input_fails_and_writes_no_report(tmp_path, name, text):
    (tmp_path / name).write_text(text)
    p = cli("--input", tmp_path / name, "--output", tmp_path / "o")
    assert p.returncode == 1 and p.stderr.startswith("ERROR:") and "Traceback" not in p.stderr
    assert not (tmp_path / "o" / "report.md").exists()


def test_missing_file_fails_cleanly(tmp_path):
    p = cli("--input", tmp_path / "nope.txt", "--output", tmp_path / "o")
    assert p.returncode == 1 and "not found" in p.stderr
