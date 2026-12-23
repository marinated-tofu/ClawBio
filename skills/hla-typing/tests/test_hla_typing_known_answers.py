"""Known-answer and property tests for hla-typing.

Every expected value here comes from outside this repository:

* Gene windows: Ensembl REST ``lookup/symbol/homo_sapiens/<gene>`` on the GRCh38
  (rest.ensembl.org) and GRCh37 (grch37.rest.ensembl.org) endpoints, retrieved
  2026-12-23. Cited per test.
* rs2395029: Ensembl REST ``variation/human/rs2395029`` (GRCh38 6:31464003,
  GRCh37 6:31431780, allele string T/G, minor allele G).
* HLA-B*57:01 proxy performance: Colombo S, Rauch A, Rotger M, et al. "The HCP5
  single-nucleotide polymorphism: a simple screening tool for prediction of
  hypersensitivity reaction to abacavir." J Infect Dis 2008;198(6):864-7,
  doi:10.1086/591184 - sensitivity 100%, specificity 99%, PPV 94%, NPV 100% in
  1,103 Swiss HIV Cohort Study participants of European ancestry.
* VCF genotype field semantics: VCFv4.3 specification section 1.6.2 (GT is a
  0-based index into REF followed by ALT, "." is a missing allele).
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "hla_typing.py"


def _load():
    spec = importlib.util.spec_from_file_location("hla_typing_kat", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    # Registered before exec so @dataclass can resolve the module's namespace.
    sys.modules["hla_typing_kat"] = module
    spec.loader.exec_module(module)
    return module


ht = _load()


def write(path: Path, rows: list[str], header: list[str] | None = None) -> Path:
    lines = header or ["#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE"]
    path.write_text("\n".join(lines + rows) + "\n")
    return path


def vcf_row(pos: int, ref: str, alt: str, gt: str, rsid: str = ".", chrom: str = "chr6") -> str:
    return f"{chrom}\t{pos}\t{rsid}\t{ref}\t{alt}\t.\tPASS\t.\tGT\t{gt}"


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


# --------------------------------------------------------------------------
# Reference tables
# --------------------------------------------------------------------------

class TestReferenceTables:
    def test_hla_b_grch38_window_matches_ensembl(self):
        """Ensembl ENSG00000234745 (HLA-B) is 6:31,353,195-31,367,067 on GRCh38, minus strand."""
        window = {w.gene: w for w in ht.load_gene_windows("GRCh38")}["HLA-B"]
        assert (window.chrom, window.start, window.end) == ("6", 31353195, 31367067)
        assert window.ensembl_gene_id == "ENSG00000234745"

    def test_hla_b_grch37_window_matches_ensembl(self):
        """Ensembl GRCh37 lookup for HLA-B is 6:31,321,649-31,324,965 - a different window."""
        window = {w.gene: w for w in ht.load_gene_windows("GRCh37")}["HLA-B"]
        assert (window.start, window.end) == (31321649, 31324965)

    def test_class_i_and_class_ii_genes_are_all_present(self):
        """The seven classical genes typed in transplantation and PGx reporting."""
        genes = {w.gene for w in ht.load_gene_windows("GRCh38")}
        assert genes == {"HLA-A", "HLA-B", "HLA-C", "HLA-DRB1", "HLA-DQA1", "HLA-DQB1", "HLA-DPB1"}

    def test_tag_snp_positions_match_ensembl_for_both_builds(self):
        """Ensembl variation/human/rs2395029: GRCh38 6:31464003, GRCh37 6:31431780, T/G."""
        assert ht.load_tag_snps("GRCh38")["rs2395029"].pos == 31464003
        assert ht.load_tag_snps("GRCh37")["rs2395029"].pos == 31431780
        tag = ht.load_tag_snps("GRCh38")["rs2395029"]
        assert (tag.ref, tag.tag_allele, tag.tagged_allele) == ("T", "G", "HLA-B*57:01")

    def test_tag_snp_performance_matches_colombo_2008(self):
        """Colombo 2008 (doi:10.1086/591184): sens 1.00, spec 0.99, PPV 0.94, NPV 1.00."""
        tag = ht.load_tag_snps("GRCh38")["rs2395029"]
        assert (tag.sensitivity, tag.specificity, tag.ppv, tag.npv) == (1.00, 0.99, 0.94, 1.00)
        assert "Colombo" in tag.citation and "10.1086/591184" in tag.citation

    def test_no_undocumented_tag_snps(self):
        """Only a tag SNP with verified published performance may ship (AGENTS.md: no hallucinated science)."""
        assert set(ht.load_tag_snps("GRCh38")) == {"rs2395029"}


# --------------------------------------------------------------------------
# Genotype parsing (VCFv4.3 section 1.6.2)
# --------------------------------------------------------------------------

class TestGenotypeDosage:
    @pytest.mark.parametrize(
        "gt,allele_index,expected",
        [
            ("0/0", 1, 0),
            ("0/1", 1, 1),
            ("1/0", 1, 1),
            ("0|1", 1, 1),
            ("1/1", 1, 2),
            ("1/2", 1, 1),   # multi-allelic: one copy of ALT1, one of ALT2
            ("1/2", 2, 1),
            ("2/2", 1, 0),   # no copy of ALT1 at all
            ("1", 1, 1),     # haploid call
            ("./.", 1, None),
            (".", 1, None),
            ("0/.", 1, None),
        ],
    )
    def test_dosage_follows_the_vcf_spec(self, gt, allele_index, expected):
        """VCFv4.3 1.6.2: GT indexes REF (0) then ALT in order; '.' is a missing allele."""
        assert ht.allele_dosage(gt, allele_index) == expected

    def test_a_partial_no_call_is_not_reported_as_reference(self):
        """'0/.' means one known reference allele and one unknown - not a confident 0/0."""
        assert ht.allele_dosage("0/.", 1) is None

    @settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    @given(
        a=st.integers(min_value=0, max_value=3),
        b=st.integers(min_value=0, max_value=3),
        sep=st.sampled_from(["/", "|"]),
        index=st.integers(min_value=1, max_value=3),
    )
    def test_dosage_is_bounded_and_order_independent(self, a, b, sep, index):
        """A diploid dosage is 0, 1 or 2, and does not depend on which allele is written first."""
        forward = ht.allele_dosage(f"{a}{sep}{b}", index)
        reverse = ht.allele_dosage(f"{b}{sep}{a}", index)
        assert forward == reverse
        assert forward in (0, 1, 2)
        assert forward == (a == index) + (b == index)

    @settings(max_examples=100, deadline=None)
    @given(gt=st.text(alphabet="012./|ACGTnan ", min_size=0, max_size=8), index=st.integers(1, 2))
    def test_unparseable_genotypes_never_become_a_confident_zero(self, gt, index):
        """Garbage in the GT field must be a no-call (None), never a confident 0 copies."""
        dosage = ht.allele_dosage(gt, index)
        assert dosage is None or dosage in (0, 1, 2)
        if dosage is not None:
            parts = [p.strip() for p in gt.strip().split(":")[0].replace("|", "/").split("/")]
            assert all(part.isdigit() for part in parts)


# --------------------------------------------------------------------------
# Locus assignment
# --------------------------------------------------------------------------

class TestLocusAssignment:
    def test_variant_inside_hla_b_is_assigned_to_hla_b(self):
        """6:31,353,872 lies inside Ensembl's HLA-B window (31,353,195-31,367,067) on GRCh38."""
        assert ht.assign_gene("6", 31353872, ht.load_gene_windows("GRCh38")) == "HLA-B"

    def test_the_same_position_is_not_in_hla_b_on_grch37(self):
        """GRCh37 HLA-B ends at 31,324,965, so a GRCh38 HLA-B position falls outside it."""
        assert ht.assign_gene("6", 31353872, ht.load_gene_windows("GRCh37")) is None

    def test_chr_prefix_and_bare_six_are_the_same_contig(self):
        windows = ht.load_gene_windows("GRCh38")
        assert ht.assign_gene("chr6", 29941300, windows) == ht.assign_gene("6", 29941300, windows) == "HLA-A"

    def test_alt_mhc_haplotype_contig_is_never_assigned_a_gene(self):
        """Ensembl lists rs2395029 on HSCHR6_MHC_COX_CTG1 at a different offset; ALT contigs
        do not share primary-path coordinates, so a gene call there would be wrong."""
        windows = ht.load_gene_windows("GRCh38")
        assert ht.assign_gene("chr6_GL000251v2_alt", 31353872, windows) is None
        assert ht.assign_gene("HSCHR6_MHC_COX_CTG1", 2941328, windows) is None


# --------------------------------------------------------------------------
# Tag SNP calling
# --------------------------------------------------------------------------

class TestTagSnpCall:
    def _call(self, rows, build="GRCh38", header=None, tmp_path=None):
        path = write(tmp_path / "in.vcf", rows, header)
        data = ht.validate_input(path, build=build)
        return ht.run_analysis(data, build=build)

    def test_heterozygous_g_is_reported_as_tag_positive(self, tmp_path):
        """rs2395029 G is the minor (tag) allele; one copy means B*57:01 proxy-positive."""
        result = self._call([vcf_row(31464003, "T", "G", "0/1", "rs2395029")], tmp_path=tmp_path)
        call = result["data"]["tag_snps"][0]
        assert call["status"] == "tag_positive"
        assert call["dosage"] == 1
        assert call["tagged_allele"] == "HLA-B*57:01"

    def test_homozygous_reference_is_reported_as_tag_negative(self, tmp_path):
        result = self._call([vcf_row(31464003, "T", "G", "0/0", "rs2395029")], tmp_path=tmp_path)
        assert result["data"]["tag_snps"][0]["status"] == "tag_negative"

    def test_missing_genotype_is_a_no_call_not_a_negative(self, tmp_path):
        """A './.' at the tag site means the site was not called. Reporting it as negative
        would turn a missing result into a reassuring one."""
        result = self._call([vcf_row(31464003, "T", "G", "./.", "rs2395029")], tmp_path=tmp_path)
        assert result["data"]["tag_snps"][0]["status"] == "no_call"

    def test_site_absent_from_the_file_is_not_genotyped(self, tmp_path):
        """An absent site is not a negative result: most VCFs hold variants only."""
        result = self._call([vcf_row(31353872, "C", "T", "1/1")], tmp_path=tmp_path)
        call = result["data"]["tag_snps"][0]
        assert call["status"] == "not_genotyped"
        assert call["dosage"] is None

    def test_multi_allelic_tag_site_counts_only_the_tag_allele(self, tmp_path):
        """With ALT 'A,G' and GT 1/2, only the second ALT is the G tag allele: dosage 1,
        not 2. Taking any ALT as the tag allele is the multi-allelic error this guards."""
        result = self._call([vcf_row(31464003, "T", "A,G", "1/2", "rs2395029")], tmp_path=tmp_path)
        call = result["data"]["tag_snps"][0]
        assert call["dosage"] == 1 and call["status"] == "tag_positive"
        assert call["multiallelic"] is True

    def test_multi_allelic_site_without_the_tag_allele_is_negative(self, tmp_path):
        result = self._call([vcf_row(31464003, "T", "A,C", "1/2", "rs2395029")], tmp_path=tmp_path)
        assert result["data"]["tag_snps"][0]["status"] == "tag_negative"

    def test_position_match_with_wrong_ref_is_refused(self, tmp_path):
        """Ensembl gives REF T at 6:31464003. A record claiming REF G there is either a
        different build or a different variant, so no call may be made from it."""
        result = self._call([vcf_row(31464003, "G", "A", "0/1")], tmp_path=tmp_path)
        call = result["data"]["tag_snps"][0]
        assert call["status"] == "reference_mismatch"
        assert call["dosage"] is None

    def test_rsid_at_the_other_builds_position_is_a_build_mismatch(self, tmp_path):
        """rs2395029 at 6:31,431,780 is the GRCh37 coordinate. Seeing it while told GRCh38
        means the file is GRCh37, and every locus assignment would be shifted."""
        result = self._call([vcf_row(31431780, "T", "G", "0/1", "rs2395029")], tmp_path=tmp_path)
        assert result["summary"]["build_warning"] is not None
        assert "GRCh37" in result["summary"]["build_warning"]
        assert result["data"]["tag_snps"][0]["status"] == "build_mismatch"

    def test_report_carries_the_published_proxy_performance_and_its_limits(self, tmp_path):
        out = tmp_path / "out"
        path = write(tmp_path / "in.vcf", [vcf_row(31464003, "T", "G", "0/1", "rs2395029")])
        assert run_cli(["--input", str(path), "--output", str(out)]).returncode == 0
        report = (out / "report.md").read_text()
        assert "94%" in report and "Colombo" in report
        assert "confirmatory" in report.lower()
        # The tag SNP is a proxy, and the report must not present it as a typed allele.
        assert "not an HLA type" in report or "not a typed allele" in report


# --------------------------------------------------------------------------
# Input validation and error paths
# --------------------------------------------------------------------------

class TestInputValidation:
    def test_empty_input_abstains_instead_of_reporting_a_clean_result(self, tmp_path):
        """Zero data lines must not read as 'analysis completed, no findings'."""
        path = write(tmp_path / "empty.vcf", [], header=["## no records"])
        out = tmp_path / "out"
        proc = run_cli(["--input", str(path), "--output", str(out)])
        assert proc.returncode == 0
        result = json.loads((out / "result.json").read_text())
        assert result["status"] == "abstained"
        assert result["summary"]["variants_parsed"] == 0
        assert "no variants" in (out / "report.md").read_text().lower()

    def test_malformed_records_are_skipped_counted_and_logged(self, tmp_path):
        """A row with two columns cannot be a variant; it must be counted, not silently dropped."""
        path = write(tmp_path / "bad.vcf", ["chr6\t31353872", vcf_row(31353872, "C", "T", "0/1"), "chr6\tNOPE\t.\tC\tT\t.\t.\t.\tGT\t0/1"])
        out = tmp_path / "out"
        proc = run_cli(["--input", str(path), "--output", str(out)])
        assert proc.returncode == 0
        result = json.loads((out / "result.json").read_text())
        assert result["summary"]["variants_parsed"] == 1
        assert result["summary"]["records_skipped"] == 2
        assert "skipped" in proc.stderr.lower()
        assert "2" in (out / "report.md").read_text()

    def test_every_record_malformed_abstains(self, tmp_path):
        path = write(tmp_path / "bad.vcf", ["chr6\t31353872", "chr6\tNOPE"])
        out = tmp_path / "out"
        assert run_cli(["--input", str(path), "--output", str(out)]).returncode == 0
        assert json.loads((out / "result.json").read_text())["status"] == "abstained"

    def test_vcf_header_declaring_the_other_build_is_a_conflict(self, tmp_path):
        """##reference=...hg19... with --build GRCh38 must warn, not quietly use GRCh38."""
        path = write(
            tmp_path / "in.vcf",
            [vcf_row(31353872, "C", "T", "0/1")],
            header=["##fileformat=VCFv4.2", "##reference=file:///ref/hg19.fa",
                    "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE"],
        )
        data = ht.validate_input(path, build="GRCh38")
        result = ht.run_analysis(data, build="GRCh38")
        assert result["summary"]["build_warning"] is not None
        assert "hg19" in result["summary"]["build_warning"] or "GRCh37" in result["summary"]["build_warning"]

    def test_tsv_input_without_a_vcf_header_is_parsed(self, tmp_path):
        """The bundled demo data is a 5-column TSV, and SKILL.md documents TSV input."""
        path = tmp_path / "in.tsv"
        path.write_text("# chrom\tpos\tref\talt\tgenotype\nchr6\t31464003\tT\tG\t0/1\n")
        data = ht.validate_input(path, build="GRCh38")
        result = ht.run_analysis(data, build="GRCh38")
        assert result["summary"]["variants_parsed"] == 1
        assert result["data"]["tag_snps"][0]["status"] == "tag_positive"

    def test_variants_off_chromosome_six_are_counted_separately(self, tmp_path):
        path = write(tmp_path / "in.vcf", [vcf_row(100, "A", "G", "0/1", chrom="chr1"),
                                           vcf_row(31353872, "C", "T", "0/1")])
        data = ht.validate_input(path, build="GRCh38")
        result = ht.run_analysis(data, build="GRCh38")
        assert result["summary"]["variants_off_chr6"] == 1
        assert result["summary"]["variants_in_hla_genes"] == 1

    def test_missing_file_exits_nonzero_with_a_message(self, tmp_path):
        proc = run_cli(["--input", str(tmp_path / "nope.vcf"), "--output", str(tmp_path / "o")])
        assert proc.returncode != 0 and "not found" in proc.stderr.lower()

    def test_unknown_build_is_rejected(self, tmp_path):
        path = write(tmp_path / "in.vcf", [vcf_row(31353872, "C", "T", "0/1")])
        proc = run_cli(["--input", str(path), "--output", str(tmp_path / "o"), "--build", "hg38x"])
        assert proc.returncode != 0


# --------------------------------------------------------------------------
# Output contract
# --------------------------------------------------------------------------

class TestOutputContract:
    def test_demo_writes_every_documented_artifact(self, tmp_path):
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        for name in ("report.md", "result.json", "tables/hla_loci.csv", "tables/tag_snps.csv",
                     "reproducibility/commands.sh", "reproducibility/environment.yml",
                     "reproducibility/checksums.sha256"):
            assert (tmp_path / name).is_file(), f"missing {name}"

    def test_demo_report_says_no_allele_level_typing_is_performed(self, tmp_path):
        """SKILL.md must not promise 2-field allele calls the method cannot make."""
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        report = (tmp_path / "report.md").read_text().lower()
        assert "does not call hla alleles" in report
        for typer in ("hla*la", "optitype", "arcashla", "t1k"):
            assert typer in report

    def test_demo_result_json_records_its_reference_datasets(self, tmp_path):
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        result = json.loads((tmp_path / "result.json").read_text())
        namespaces = {d["namespace"] for d in result["datasets"]}
        assert any("ensembl" in n for n in namespaces)

    def test_locus_table_has_one_row_per_gene(self, tmp_path):
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        rows = (tmp_path / "tables" / "hla_loci.csv").read_text().strip().splitlines()
        assert len(rows) == 8  # header + seven genes
        assert rows[0].startswith("gene,")

    def test_commands_sh_replays_from_any_directory(self, tmp_path):
        """AGENTS.md: write_portable_commands_sh, so a copied bundle replays."""
        out = tmp_path / "out"
        assert run_cli(["--demo", "--output", str(out)]).returncode == 0
        commands = (out / "reproducibility" / "commands.sh").read_text()
        assert "CLAWBIO_ROOT" in commands and "$OUTPUT_DIR" in commands
        assert str(SKILL_DIR) not in commands

    def test_outputs_never_contain_the_input_absolute_path(self, tmp_path):
        inp = write(tmp_path / "patient_sample.vcf", [vcf_row(31464003, "T", "G", "0/1", "rs2395029")])
        out = tmp_path / "out"
        assert run_cli(["--input", str(inp), "--output", str(out)]).returncode == 0
        for name in ("report.md", "result.json"):
            assert str(inp.parent) not in (out / name).read_text()
        assert "patient_sample.vcf" in (out / "report.md").read_text()


# --------------------------------------------------------------------------
# Order independence
# --------------------------------------------------------------------------

@settings(max_examples=25, deadline=None)
@given(order=st.permutations([
    vcf_row(31464003, "T", "G", "0/1", "rs2395029"),
    vcf_row(31353872, "C", "T", "1/1"),
    vcf_row(29941300, "A", "G", "0/1"),
    vcf_row(32580000, "G", "A", "./."),
]))
def test_result_does_not_depend_on_record_order(tmp_path_factory, order):
    """Counts built from a file scan must not depend on the order of the records."""
    base = None
    for i, rows in enumerate([list(order), list(reversed(list(order)))]):
        path = write(tmp_path_factory.mktemp(f"o{i}") / "in.vcf", rows)
        data = ht.validate_input(path, build="GRCh38")
        summary = ht.run_analysis(data, build="GRCh38")["summary"]
        summary.pop("input_file", None)
        if base is None:
            base = summary
        assert summary == base


class TestOverlappingWindows:
    """HLA-DQA1 6:32,628,179-32,659,533 and HLA-DQB1 6:32,640,622-32,668,383 overlap on
    GRCh38 (Ensembl REST lookup/symbol, retrieved 2026-12-23), so 6:32,650,000 is in both."""

    def test_a_position_in_two_windows_is_reported_under_both(self):
        assert ht.assign_genes("chr6", 32650000, ht.load_gene_windows("GRCh38")) == ["HLA-DQA1", "HLA-DQB1"]

    def test_overlap_is_counted_once_in_the_total_and_flagged(self, tmp_path):
        path = write(tmp_path / "in.vcf", [vcf_row(32650000, "C", "G", "0/1")])
        result = ht.run_analysis(ht.validate_input(path, build="GRCh38"), build="GRCh38")
        loci = {row["gene"]: row for row in result["data"]["loci"]}
        assert loci["HLA-DQA1"]["variants"] == 1 and loci["HLA-DQB1"]["variants"] == 1
        assert result["summary"]["variants_in_hla_genes"] == 1
        assert result["summary"]["variants_in_overlapping_windows"] == 1
