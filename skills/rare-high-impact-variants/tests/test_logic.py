"""Domain-correctness tests for rare-high-impact-variants.

These verify the counting logic itself, not just the CLI contract: a variant is
counted only when it is carried, high-impact (loss-of-function) and rare.
"""
import subprocess
import sys
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
DEMO = SKILL_DIR / "demo_input.txt"


def _load():
    spec = spec_from_file_location("rhi", SKILL_DIR / "rare_high_impact_variants.py")
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mod():
    return _load()


@pytest.fixture(scope="module")
def demo_result(mod):
    return mod.run_analysis(mod.validate_input(DEMO))


def test_demo_counts_are_exact(demo_result):
    assert demo_result["variants_processed"] == 7
    assert demo_result["carried_variants"] == 6
    assert demo_result["high_impact_carried"] == 5
    # Only documented-rare variants count toward the headline (GENE1, GENE5, GENE7).
    assert demo_result["rare_high_impact_count"] == 3


def test_rarity_bands_sum_to_headline(demo_result):
    r = demo_result["by_rarity"]
    assert r == {"ultra_rare": 1, "rare": 2}
    assert sum(r.values()) == demo_result["rare_high_impact_count"]


def test_frequency_unknown_is_separated_not_counted_as_rare(demo_result):
    # GENE2 is a frameshift with no population frequency: high-impact, but not "rare".
    assert demo_result["high_impact_frequency_unknown"] == 1
    assert "GENE2" not in {f["gene"] for f in demo_result["findings"]}
    assert "GENE2" in demo_result["frequency_unknown_genes"]


def test_common_high_impact_counted_separately(demo_result):
    # GENE3 splice_donor AF 0.25 is high-impact but common.
    assert demo_result["high_impact_common"] == 1


def test_common_high_impact_is_excluded(demo_result):
    # GENE3 is a splice_donor (high-impact) but common (AF 0.25): high-impact, not rare.
    genes = {f["gene"] for f in demo_result["findings"]}
    assert "GENE3" not in genes


def test_missense_is_not_high_impact(demo_result):
    # GENE4 is a rare missense: rare but NOT loss-of-function, so excluded.
    genes = {f["gene"] for f in demo_result["findings"]}
    assert "GENE4" not in genes


def test_homref_is_not_carried(demo_result):
    # GENE6 is a rare frameshift but genotype 0/0: not carried.
    genes = {f["gene"] for f in demo_result["findings"]}
    assert "GENE6" not in genes


def test_stricter_threshold_drops_the_rare_band(mod):
    # At AF < 0.001 only GENE1 (0.0002) stays rare; GENE5 (0.004) and GENE7 (0.002)
    # become common; GENE2 remains frequency-unknown throughout.
    res = mod.run_analysis(mod.validate_input(DEMO), max_af=0.001)
    assert res["rare_high_impact_count"] == 1


def test_high_impact_term_matching(mod):
    assert mod._is_high_impact("SO:0001587|nonsense")
    assert mod._is_high_impact("SO:0001589|frameshift_variant")
    assert mod._is_high_impact("splice_acceptor_variant")
    assert not mod._is_high_impact("SO:0001583|missense_variant")
    assert not mod._is_high_impact("synonymous_variant")


# Ensembl's predicted-consequence table gives the splice *region* terms LOW or
# MODIFIER impact, while only the whole terms splice_donor_variant (SO:0001575)
# and splice_acceptor_variant (SO:0001574) are HIGH:
# https://www.ensembl.org/info/genome/variation/prediction/predicted_data.html
LOW_IMPACT_SPLICE_TERMS = (
    "splice_donor_region_variant",          # SO:0002170, LOW
    "splice_donor_5th_base_variant",        # SO:0001787, LOW
    "splice_polypyrimidine_tract_variant",  # SO:0002169, LOW
    "splice_region_variant",                # SO:0001630, LOW
)

NON_LOF_TERMS = LOW_IMPACT_SPLICE_TERMS + (
    "missense_variant",
    "synonymous_variant",
    "intron_variant",
    "5_prime_UTR_variant",
    "upstream_gene_variant",
)


def test_low_impact_splice_terms_are_not_loss_of_function(mod):
    for term in LOW_IMPACT_SPLICE_TERMS:
        assert not mod._is_high_impact(term), term


def test_a_low_impact_splice_term_is_not_credited_next_to_other_low_terms(mod):
    assert not mod._is_high_impact(
        "splice_polypyrimidine_tract_variant&splice_donor_5th_base_variant")


def test_whole_loss_of_function_terms_are_still_matched(mod):
    assert mod._is_high_impact("stop_gained&splice_region_variant")
    assert mod._is_high_impact("SO:0001575|splice_donor_variant")
    assert mod._is_high_impact("T|frameshift_variant|HIGH|GENE1|ENSG1")


@given(
    terms=st.lists(st.sampled_from(NON_LOF_TERMS), min_size=1, max_size=4),
    sep=st.sampled_from(("&", ",", "|", ";")),
)
@example(terms=["splice_donor_region_variant"], sep="&")
def test_no_combination_of_non_lof_terms_is_loss_of_function(mod, terms, sep):
    assert not mod._is_high_impact(sep.join(terms))


def test_carried_and_zygosity(mod):
    assert mod._carries_alt("0/1") and mod._carries_alt("1/1") and mod._carries_alt("0|1")
    assert not mod._carries_alt("0/0") and not mod._carries_alt("./.")
    assert mod._zygosity("1/1") == "hom"
    assert mod._zygosity("0/1") == "het"


def test_empty_input_is_zero(mod, tmp_path):
    empty = tmp_path / "empty.vcf"
    empty.write_text("##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n")
    res = mod.run_analysis(mod.validate_input(empty))
    assert res["rare_high_impact_count"] == 0
    assert res["carried_variants"] == 0


# ---------------------------------------------------------------------------
# Regression — a non-finite INFO frequency is refused, never banded as rare
# ---------------------------------------------------------------------------
VCF_HEADER = (
    "##fileformat=VCFv4.2\n"
    "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
)


def _write_vcf(tmp_path, *rows):
    path = tmp_path / "in.vcf"
    path.write_text(VCF_HEADER + "".join(row + "\n" for row in rows))
    return path


def test_a_non_finite_frequency_is_refused_naming_the_variant_and_info_key(mod, tmp_path):
    vcf = _write_vcf(
        tmp_path,
        "1\t3000\trsC\tC\tT\t.\tPASS\tConsequence=stop_gained;gnomAD_AF=NaN;SYMBOL=GENEC\tGT\t0/1",
    )
    with pytest.raises(ValueError) as exc:
        mod.validate_input(vcf)
    message = str(exc.value)
    assert "gnomAD_AF" in message
    assert "1:3000" in message


def test_the_cli_refuses_a_non_finite_frequency_instead_of_reporting_it(mod, tmp_path):
    vcf = _write_vcf(
        tmp_path,
        "1\t3000\trsC\tC\tT\t.\tPASS\tConsequence=stop_gained;gnomAD_AF=NaN;SYMBOL=GENEC\tGT\t0/1",
    )
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "rare_high_impact_variants.py"),
         "--input", str(vcf), "--output", str(out)],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert "gnomAD_AF" in proc.stderr
    assert not (out / "result.json").exists()


@given(raw=st.sampled_from(["NaN", "nan", "inf", "-inf", "Infinity", "-nan"]))
@example(raw="NaN")
def test_no_non_finite_frequency_is_ever_banded_rare(mod, tmp_path_factory, raw):
    """A non-finite AF compares False against every threshold, so it slips past
    both the rarity and the commonness test and lands in the headline count."""
    tmp_path = tmp_path_factory.mktemp("nonfinite")
    vcf = _write_vcf(
        tmp_path,
        f"1\t3000\trsC\tC\tT\t.\tPASS\tConsequence=stop_gained;gnomAD_AF={raw}\tGT\t0/1",
    )
    with pytest.raises(ValueError):
        mod.validate_input(vcf)


# ---------------------------------------------------------------------------
# Regression — a sites-only VCF carries no genotype, so nothing is "carried"
# ---------------------------------------------------------------------------
# ClinVar's own GRCh38 release VCF is sites-only (eight columns, no FORMAT) and
# carries exactly the INFO keys this skill parses (MC, AF_EXAC, GENEINFO,
# CLNSIG): https://ftp.ncbi.nlm.nih.gov/pub/clinvar/vcf_GRCh38/ — so it is read
# without error, and every record would be reported as a carried homozygote.
SITES_ONLY_HEADER = (
    "##fileformat=VCFv4.2\n"
    "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
)

SITES_ONLY_ROWS = (
    "17\t43093220\t55555\tG\tA\t.\t.\t"
    "MC=SO:0001587|nonsense;AF_EXAC=0.000008;GENEINFO=BRCA1:672;CLNSIG=Pathogenic",
    "13\t32340301\t66666\tCT\tC\t.\t.\t"
    "MC=SO:0001589|frameshift_variant;AF_EXAC=0.00002;GENEINFO=BRCA2:675;CLNSIG=Pathogenic",
)


def _write_sites_only_vcf(tmp_path):
    path = tmp_path / "sites_only.vcf"
    path.write_text(SITES_ONLY_HEADER + "".join(r + "\n" for r in SITES_ONLY_ROWS))
    return path


def test_a_sites_only_vcf_is_refused_because_carriage_is_undeterminable(mod, tmp_path):
    with pytest.raises(ValueError) as exc:
        mod.validate_input(_write_sites_only_vcf(tmp_path))
    message = str(exc.value)
    assert "FORMAT" in message
    assert "17:43093220" in message


def test_the_cli_refuses_a_sites_only_vcf_instead_of_calling_it_homozygous(mod, tmp_path):
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "rare_high_impact_variants.py"),
         "--input", str(_write_sites_only_vcf(tmp_path)), "--output", str(out)],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert "FORMAT" in proc.stderr
    assert not (out / "result.json").exists()


def test_a_sites_only_header_with_no_records_still_reports_nothing(mod, tmp_path):
    path = tmp_path / "header_only.vcf"
    path.write_text(SITES_ONLY_HEADER)
    result = mod.run_analysis(mod.validate_input(path))
    assert result["carried_variants"] == 0
    assert result["rare_high_impact_count"] == 0


# ---------------------------------------------------------------------------
# Regression — a count needs annotations; an unannotated VCF cannot produce one
# ---------------------------------------------------------------------------
# A raw GATK callset carries QUAL/INFO statistics (AC, AF, DP, MQ, QD, SOR) and
# no molecular consequence at all. "AF" there is the sample's own alternate
# allele fraction, not a population frequency. With no MC / Consequence / ANN
# key, every record falls out of the high-impact test, and "0 rare high-impact
# variants carried" reads as a negative result rather than as no result.
UNANNOTATED_ROWS = (
    "chr20\t65900\t.\tG\tA\t1278.06\tPASS\tAC=2;AF=1;AN=2;DP=35;MQ=60;QD=30.12\tGT\t1/1",
    "chr20\t66370\t.\tG\tA\t1634.06\tPASS\tAC=2;AF=1;AN=2;DP=44;MQ=60;QD=29.53\tGT\t1/1",
    "chr20\t68749\t.\tT\tC\t1952.06\tPASS\tAC=1;AF=0.5;AN=2;DP=50;MQ=60;QD=26.93\tGT\t0/1",
)


def test_a_vcf_with_no_consequence_annotation_is_refused_not_counted(mod, tmp_path):
    vcf = _write_vcf(tmp_path, *UNANNOTATED_ROWS)
    with pytest.raises(ValueError) as exc:
        mod.run_analysis(mod.validate_input(vcf))
    message = str(exc.value)
    assert "consequence" in message.lower()
    assert "3" in message  # the number of records that carried none


def test_the_cli_refuses_an_unannotated_vcf_instead_of_reporting_zero(mod, tmp_path):
    vcf = _write_vcf(tmp_path, *UNANNOTATED_ROWS)
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "rare_high_impact_variants.py"),
         "--input", str(vcf), "--output", str(out)],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert "consequence" in proc.stderr.lower()
    assert not (out / "result.json").exists()
    assert not (out / "report.md").exists()


def test_a_partly_annotated_vcf_still_reports_and_says_how_many_were_annotated(
    mod, tmp_path
):
    vcf = _write_vcf(
        tmp_path,
        *UNANNOTATED_ROWS,
        "chr20\t70000\trs1\tC\tT\t.\tPASS\tMC=SO:0001587|nonsense;AF_TGP=0.0002;GENEINFO=GENE1:1\tGT\t0/1",
    )
    result = mod.run_analysis(mod.validate_input(vcf))
    assert result["variants_processed"] == 4
    assert result["consequence_annotated_carried"] == 1
    assert result["rare_high_impact_count"] == 1
