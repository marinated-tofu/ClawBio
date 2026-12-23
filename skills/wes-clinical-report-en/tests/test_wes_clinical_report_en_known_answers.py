"""Known-answer tests for the English WES report: what the PDF tells the reader about an input we control.

Expected values come from the input itself (hand-counted) or from the source cited in each docstring.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

pytest.importorskip("reportlab")
pypdf = pytest.importorskip("pypdf")

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))

import wes_clinical_report_en as wes  # noqa: E402

SCRIPT = SKILL / "wes_clinical_report_en.py"
PDF = "{}_WES_Clinical_Report.pdf"

HEADER = "> **Project** P-77 | **Platform** Test sequencer | **Reference** GRCh38/hg38"
SUMMARY = "| Metric | Count |\n|---|---|\n| Total SNP variants | 25,432 |\n| Rare + computationally damaging | 0 |\n"
PLP_HEAD = ("| Gene | Variant | Zygosity | Classification | Consequence | Associated Condition |\n"
            "|---|---|---|---|---|---|\n")
PGX_HEAD = ("| Gene | Variant | Allele | Zygosity | Clinical Effect | Affected Medications |\n"
            "|---|---|---|---|---|---|\n")


def markdown(sample="Patient-07", header=HEADER, **bodies):
    """A report with every section; pass s1..s7 to replace a body, or None to leave the section out."""
    default = {"s1": SUMMARY, "s2": PLP_HEAD + "| BRCA2 | c.5946delT | Het | Pathogenic | frameshift deletion | Breast cancer |\n",
               "s3": PGX_HEAD, "s4": "None.", "s5": "None.", "s6": "None.", "s7": "None."}
    default.update(bodies)
    parts = [f"# Whole Exome Sequencing Report: {sample}\n{header}\n\n---"]
    for (key, body), title in zip(sorted(default.items()), wes.EXPECTED_SECTIONS):
        if body is not None:
            parts.append(f"## {key[1]}. {title}\n\n{body}")
    return "\n\n".join(parts) + "\n"


@pytest.fixture
def run(tmp_path):
    """Write a report, run the CLI on it and return (exit code, PDF text, result.json)."""
    def go(text, name="Patient-07", *extra):
        source = tmp_path / f"{name}_WES_Report.md"
        source.write_text(text, encoding="utf-8")
        out = tmp_path / "out"
        done = subprocess.run([sys.executable, str(SCRIPT), "--input", str(source), "--output", str(out), *extra],
                              capture_output=True, text=True, timeout=120)
        pdf = out / PDF.format(name)
        words = " ".join(" ".join(p.extract_text() for p in pypdf.PdfReader(pdf).pages).split()) if pdf.exists() else ""
        return done.returncode, words, json.loads((out / "result.json").read_text())
    return go


@pytest.mark.parametrize("label,want", [
    ("Pathogenic", "pathogenic"), ("Likely_pathogenic", "likely_pathogenic"), ("Likely pathogenic", "likely_pathogenic"),
    ("Pathogenic/Likely_pathogenic", "pathogenic"), ("Pathogenic/LP", "pathogenic"),
    ("Conflicting_classifications_of_pathogenicity", "conflicting"),
    ("Conflicting_interpretations_of_pathogenicity", "conflicting"), ("Uncertain_significance", "other"),
    ("Benign/Likely_benign", "other"), ("not pathogenic", "other"), ("", "other"),
])
def test_clinvar_labels(label, want):
    """Labels ClinVar puts in CLNSIG: https://www.ncbi.nlm.nih.gov/clinvar/docs/clinsig/ . ANNOVAR writes
    'Likely_pathogenic'; the old test for the word 'Pathogenic' dropped it, and the PDF said none was found."""
    assert wes.classify(label) == want


def test_likely_pathogenic_variant_reaches_the_summary(run):
    code, text, result = run(markdown(s2=PLP_HEAD + "| MSH2 | c.942+3A>T | Het | Likely_pathogenic | splicing | Lynch syndrome |\n"))
    assert code == 0 and "likely pathogenic (1)" in text and "MSH2" in text
    assert [v["gene"] for v in result["data"]["samples"][0]["plp_variants"]] == ["MSH2"]


def test_empty_cell_does_not_shift_the_columns(run):
    """An empty Zygosity cell was removed, so Classification was read from Consequence and the variant vanished."""
    code, text, result = run(markdown(s2=PLP_HEAD + "| BRCA1 | c.68_69del |  | Pathogenic | frameshift deletion | Breast cancer |\n"))
    variant, = result["data"]["samples"][0]["plp_variants"]
    assert variant["gene"] == "BRCA1" and variant["zygosity"] == "" and "Zygosity is not stated for: BRCA1" in text


def test_missing_section_is_not_a_negative_result(run):
    code, text, result = run(markdown(s2=None))
    assert code == 0 and "could not be assessed" in text and "lists no variants reported" not in text
    assert result["data"]["samples"][0]["plp_assessed"] is False


def test_true_negative_is_reported_with_its_limit(run):
    _, text, _ = run(markdown(s2="0 variants.", s1=SUMMARY + "| ClinVar Pathogenic / Likely Pathogenic | 0 |\n"))
    assert "lists no variants reported" in text and "does not exclude a genetic cause" in text


def test_stated_and_listed_counts_that_differ_are_flagged(run):
    """8 stated, 1 listed: 7 findings are missing from the table."""
    _, text, _ = run(markdown(s1=SUMMARY + "| ClinVar Pathogenic / Likely Pathogenic | 8 |\n"))
    assert "states 8 ClinVar pathogenic/likely pathogenic variant(s) but lists 1" in text


def test_every_plp_row_is_printed(run):
    """Tables stopped at 20 rows, so finding 21 onwards was missing from the section that matters most."""
    rows = "".join(f"| GENE{i:02d} | c.{i}A>G | Het | Pathogenic | missense SNV | - |\n" for i in range(1, 31))
    _, text, _ = run(markdown(s2=PLP_HEAD + rows))
    assert text.count("GENE30") >= 2


def test_cover_shows_the_builds_and_platform_of_the_input(run):
    """The cover always said GRCh38, NovaSeq and GATK 4.3.0, whatever the input said."""
    _, text, result = run(markdown(header="> **Project** P-77 | **Platform** Test sequencer | **Reference** GRCh37/hg19"))
    assert "GRCh37/hg19" in text and "GRCh38" not in text and "NovaSeq" not in text and "GATK" not in text
    assert "P-77" in text and "X202SC26016276" not in text and "Corpas" not in text


def test_conflicting_builds_are_flagged(run):
    _, text, _ = run(markdown(s7="Reads were aligned to hg19 with BWA."))
    assert "names both GRCh37/hg19 and GRCh38/hg38" in text


def test_file_for_one_sample_naming_another_is_refused(run):
    """Sample swap: the PDF would carry one person's name on another person's results."""
    code, text, result = run(markdown(sample="Patient-08"))
    assert code == 1 and text == "" and "Patient-08" in result["data"]["samples"][0]["error"]


def test_single_copy_is_not_called_a_metaboliser_phenotype(run):
    """CYP2D6 *4 on one chromosome with *1 on the other is an intermediate metaboliser (CPIC activity score 1),
    not a poor one: Caudle 2020, Clin Transl Sci 13:116. A no-call is not a finding either way."""
    _, text, _ = run(markdown(s3=PGX_HEAD + "| CYP2D6 | rs3892097 | *4 | Het | Slow metaboliser | codeine |\n"
                                            "| DPYD | rs3918290 | *2A | no call | Decreased function | fluorouracil |\n"))
    assert "CYP2D6 *4 (one copy" in text and "not a metaboliser phenotype" in text
    assert "No usable genotype for the pharmacogenomic marker(s) in DPYD" in text and "DPYD *2A (" not in text


@pytest.mark.parametrize("sentence,ratio,flag", [
    ("The homozygosity to heterozygosity ratio is **2.35**.", 2.35, True),
    ("The Hom/Het ratio is 0.62.", 0.62, False),
    ("The heterozygous to homozygous ratio is 2.0.", 0.5, False),
    ("The Het/Hom ratio = 0.40.", 2.5, True),
])
def test_homozygosity_direction_and_range(run, sentence, ratio, flag):
    """Het/Hom medians are 1.4 (Asian) to 2.0 (African) in 1000 Genomes: Wang 2015, Bioinformatics 31:318,
    PMC4308666. So Hom/Het is 0.5 to 0.7; the report called 1.5 normal, and read a normal Het/Hom of 2.1 as consanguinity."""
    _, text, result = run(markdown(s1=SUMMARY + "\n" + sentence + "\n"))
    assert result["data"]["samples"][0]["hom_het_ratio"] == pytest.approx(ratio)
    assert ("Homozygosity is elevated" in text) is flag


def test_awkward_text_still_makes_a_pdf(run):
    """A rare-variant count of `1,245` stopped the PDF, with exit code 0; star alleles lost their asterisks (`4/17`);
    Greek letters and >= signs, absent from the PDF fonts, printed as boxes."""
    s1 = SUMMARY.replace("| 0 |", "| 1,245 |").replace("25,432", "N/A")
    code, text, _ = run(markdown(s1=s1, s2=PLP_HEAD + "| HBB | c.20A>T | Hom | Pathogenic | AF <0.001 & CADD \u226520 | \u03b2-thalassaemia |\n",
                                 s6="CYP2D6 *4/*17 and *10 were seen, *emphasised*."))
    assert code == 0 and "<0.001 &" in text and ">=20" in text and "beta-thalassaemia" in text
    assert "*4/*17 and *10" in text and "1,245 rare variants predicted" in text


@pytest.mark.parametrize("args", [["--input", "nothing.md"], ["--report-dir", "."]])
def test_nothing_made_is_a_failure(tmp_path, args):
    done = subprocess.run([sys.executable, str(SCRIPT), *args, "--output", str(tmp_path / "o")], cwd=tmp_path, capture_output=True)
    assert done.returncode == 1
    assert json.loads((tmp_path / "o" / "result.json").read_text())["status"] == "error"


def test_not_a_wes_report_is_refused(run):
    code, text, result = run("# Shopping list\n\n- milk\n")
    assert code == 1 and text == "" and "WES" in result["data"]["samples"][0]["error"]


def test_ancestry_fractions_and_single_component(tmp_path, run):
    (tmp_path / "ancestry_results.json").write_text(json.dumps(
        {"Patient-07": {"n_markers": 1200, "proportions": {"European": 1.0, "African": 0.0}}}))
    _, text, _ = run(markdown(), "Patient-07", "--ancestry-dir", str(tmp_path))
    assert "European (100.0%)." in text


def test_demo_is_labelled_synthetic_and_replays(tmp_path):
    out = tmp_path / "out"
    subprocess.run([sys.executable, str(SCRIPT), "--demo", "--output", str(out)], check=True, cwd=tmp_path)
    text = " ".join(p.extract_text() for p in pypdf.PdfReader(out / PDF.format("demo")).pages)
    assert "SYNTHETIC" in text and "ClawBio is a research and educational tool" in " ".join(text.split())
    subprocess.run(["sha256sum", "-c", "reproducibility/checksums.sha256"], cwd=out, check=True)
    copy = tmp_path / "copy"
    out.rename(copy)
    done = subprocess.run(["bash", str(copy / "reproducibility" / "commands.sh")], capture_output=True, text=True,
                          env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable, "CLAWBIO_ROOT": str(SKILL.parents[1])})
    assert done.returncode == 0, done.stderr


cell = st.text(st.characters(blacklist_categories=("Cs", "Cc", "Zl", "Zp"), blacklist_characters="|\\*"), max_size=12).map(str.strip)


@settings(deadline=None)
@given(st.integers(2, 6).flatmap(lambda n: st.tuples(
    st.lists(cell.filter(bool), min_size=n, max_size=n),
    st.lists(st.lists(cell, min_size=n, max_size=n).filter(any), max_size=4))))
def test_tables_round_trip(table):
    """Whatever is empty, each value comes back under its own column."""
    headers, rows = table
    lines = [headers, ["---"] * len(headers), *rows]
    assert wes.parse_table("\n".join("| " + " | ".join(line) + " |" for line in lines)) == (headers, rows)


@given(st.text(max_size=40))
def test_text_never_breaks_pdf_markup(text):
    from reportlab.platypus import Paragraph
    Paragraph(wes.clean_md_text(text), wes.build_styles()["body"])


@given(st.integers(0, 10**9))
def test_counts_round_trip(number):
    assert wes.count_value(wes.fmt_count(number)) == wes.count_value(f"{number:,}") == number


def test_effect_column_is_headed_as_the_alleles_effect(run):
    """A star allele has an effect; a phenotype needs both alleles (CPIC clopidogrel 2022, PMC9287492, Table 1)."""
    _, text, _ = run(markdown(s3=PGX_HEAD + "| CYP2C19 | rs4244285 | *2 | Het | Slow metaboliser | clopidogrel |\n"))
    assert "Allele effect" in text and "Clinical Effect" not in text
