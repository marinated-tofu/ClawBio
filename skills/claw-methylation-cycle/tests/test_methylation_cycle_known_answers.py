"""Known-answer and property tests for claw-methylation-cycle.

Where each expected value comes from, none of it computed with the code under test:

* Forward-strand alleles (what a 23andMe/AncestryDNA file contains): Ensembl REST
  `variation/human/<rsid>`, retrieved 2026-12-23 -
  rs1801133 `G/A/C` at GRCh38 1:11,796,321 strand 1; rs1801131 `T/G` at 1:11,794,419;
  rs234706 `G/A` at 21:43,065,240; rs4680 `G/A` at 22:19,963,748.
  (rs1979277 could not be retrieved before the session's fetch budget ran out; its
  forward-strand pair is therefore not pinned here.)
* Residual MTHFR activity values: the function's own documented contract in
  `compute_mthfr_combined`, which cites Frosst et al. 1995 (doi:10.1038/ng0595-111) for
  C677T and van der Put et al. 1998 (doi:10.1086/301927) for A1298C and the compound
  genotypes; the same table appears in SKILL.md "Enzymatic Activity Estimates".
* Safety Rule 6 in SKILL.md: "Unknown SNPs or SNPs not in the input must be reported as
  'Not assessed' - never assume wildtype."
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "methylation_cycle.py"


def _load():
    spec = importlib.util.spec_from_file_location("methylation_cycle_kat", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["methylation_cycle_kat"] = module
    spec.loader.exec_module(module)
    return module


mc = _load()

HEADER = "rsid\tchromosome\tposition\tgenotype"
FULL_WILDTYPE = {
    "rs1801133": "GG", "rs1801131": "TT", "rs1801394": "AA", "rs1805087": "AA",
    "rs234706": "GG", "rs3733890": "GG", "rs1979277": "GG", "rs4680": "GG",
    "rs819147": "CC",
}


def write_genotypes(path: Path, genotypes: dict[str, str]) -> Path:
    lines = [HEADER] + [f"{rsid}\t1\t1000\t{gt}" for rsid, gt in genotypes.items()]
    path.write_text("\n".join(lines) + "\n")
    return path


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def analyse(genotypes: dict[str, str]) -> dict:
    return mc.analyse(genotypes)


# --------------------------------------------------------------------------
# Strand handling
# --------------------------------------------------------------------------

class TestForwardStrandAlleles:
    """A consumer file reports the forward strand; the panel names coding-strand alleles."""

    @pytest.mark.parametrize("rsid,forward_pair,forward_risk", [
        ("rs1801133", ("G", "A"), "A"),   # Ensembl allele_string G/A/C, 1:11,796,321 strand 1
        ("rs1801131", ("T", "G"), "G"),   # Ensembl allele_string T/G, 1:11,794,419 strand 1
        ("rs234706", ("G", "A"), "A"),    # Ensembl allele_string G/A, 21:43,065,240 strand 1
    ])
    def test_panel_forward_alleles_match_ensembl(self, rsid, forward_pair, forward_risk):
        entry = mc.PANEL[rsid]
        assert tuple(entry["plus_strand_alleles"]) == forward_pair
        assert entry["plus_strand_risk_allele"] == forward_risk

    def test_rs4680_needs_no_strand_flip(self):
        """Ensembl gives rs4680 as G/A on the forward strand and the panel's risk allele is
        A (the Met allele), so no forward-strand mapping is required."""
        assert mc.PANEL["rs4680"]["risk_allele"] == "A"
        assert "plus_strand_alleles" not in mc.PANEL["rs4680"]

    def test_the_same_carrier_scores_the_same_on_either_strand(self):
        """CT (coding) and AG (forward) are the same C677T heterozygote."""
        coding = mc.count_risk_alleles("CT", "T", mc.PANEL["rs1801133"])
        forward = mc.count_risk_alleles("AG", "T", mc.PANEL["rs1801133"])
        assert coding == forward == 1

    def test_forward_homozygous_risk_is_two_copies(self):
        assert mc.count_risk_alleles("AA", "T", mc.PANEL["rs1801133"]) == 2
        assert mc.count_risk_alleles("GG", "T", mc.PANEL["rs1801133"]) == 0


# --------------------------------------------------------------------------
# MTHFR combined activity (documented contract + cited sources)
# --------------------------------------------------------------------------

class TestMthfrCombined:
    @pytest.mark.parametrize("c677t,a1298c,expected", [
        (0, 0, 100),   # no risk alleles
        (1, 0, 65),    # C677T het, Frosst 1995
        (2, 0, 30),    # C677T hom, Frosst 1995
        (0, 1, 80),    # A1298C het: no published percentage, interpolated
        (0, 2, 60),    # A1298C hom, Weisberg 1998 "approximately 60% of control"
        (1, 1, 55),    # compound het, Weisberg 1998 "50-60% of control activity"
        (2, 1, 25),    # C677T hom + A1298C het: no published figure, set below 677TT
        (1, 2, 50),    # C677T het + A1298C hom: no published figure, set at the
                       # bottom of Weisberg's compound-het range
    ])
    def test_documented_values(self, c677t, a1298c, expected):
        assert mc.compute_mthfr_combined(c677t, a1298c) == expected

    def test_compound_het_matches_weisberg_1998_assay(self):
        """Weisberg I et al., Mol Genet Metab 1998;64(3):169-72 (PMID 9719624).

        The abstract reports that C677T/A1298C compound heterozygotes "had 50-60%
        of control activity", and A1298C homozygotes "approximately 60% of control
        activity in lymphocytes". Read 2026-12-23 from
        https://pubmed.ncbi.nlm.nih.gov/9719624/

        Up to v0.2.0 this skill returned 15% for the compound heterozygote, citing
        van der Put 1998 (doi:10.1086/301927) - a paper that reports significance
        tests, not activity percentages. The 15% figure drove BH4 down to 13% and
        both neurotransmitter axes to "Severely Reduced" for a common genotype.
        """
        assert 50 <= mc.compute_mthfr_combined(1, 1) <= 60
        assert mc.compute_mthfr_combined(0, 2) == 60

    def test_compound_het_is_worse_than_either_alone(self):
        """SKILL.md gotcha 2: the combined effect is synergistic, not multiplicative."""
        both = mc.compute_mthfr_combined(1, 1)
        assert both < mc.compute_mthfr_combined(1, 0)
        assert both < mc.compute_mthfr_combined(0, 1)
        assert both != round(65 / 100 * 80)  # not activity(677) x activity(1298)

    @settings(max_examples=50, deadline=None)
    @given(c677t=st.integers(0, 2), a1298c=st.integers(0, 2))
    def test_more_risk_alleles_never_raise_activity(self, c677t, a1298c):
        """Monotonicity: adding a risk allele must not increase estimated activity."""
        base = mc.compute_mthfr_combined(c677t, a1298c)
        if c677t < 2:
            assert mc.compute_mthfr_combined(c677t + 1, a1298c) <= base
        if a1298c < 2:
            assert mc.compute_mthfr_combined(c677t, a1298c + 1) <= base

    @settings(max_examples=50, deadline=None)
    @given(c677t=st.integers(0, 2), a1298c=st.integers(0, 2))
    def test_activity_stays_a_percentage(self, c677t, a1298c):
        assert 0 <= mc.compute_mthfr_combined(c677t, a1298c) <= 100


# --------------------------------------------------------------------------
# Safety Rule 6: never assume wildtype
# --------------------------------------------------------------------------

class TestNotAssessed:
    def test_a_single_genotyped_snp_does_not_produce_a_normal_bh4(self):
        """SKILL.md Safety Rule 6. Measured before the fix: a file with only rs4680 gave
        'BH4 Axis Capacity 100/100 NORMAL', 'MTHFR combined activity 100%' and
        'Dopamine/Serotonin: Within Normal Range' with MTHFR never genotyped."""
        result = analyse({"rs4680": "GG"})
        summary = result["summary"]
        assert summary["bh4_axis_capacity"] is None
        assert summary["mthfr_combined_activity"] is None
        assert summary["mthfr_compound_heterozygous"] is None
        assert summary["dopamine_synthesis_impact"].lower().startswith("not assessed")
        assert summary["serotonin_synthesis_impact"].lower().startswith("not assessed")

    def test_nmc_is_not_interpretable_at_low_coverage(self):
        result = analyse({"rs4680": "GG"})
        assert result["summary"]["nmc_coverage_pct"] == 10
        assert result["summary"]["nmc_interpretable"] is False

    def test_nmc_requires_mthfr(self):
        """MTHFR carries weight 0.35, the single largest term; without it the composite is
        not a methylation-capacity estimate whatever the other genes say."""
        without_mthfr = {k: v for k, v in FULL_WILDTYPE.items()
                         if k not in ("rs1801133", "rs1801131")}
        result = analyse(without_mthfr)
        assert result["summary"]["nmc_interpretable"] is False
        assert result["summary"]["mthfr_combined_activity"] is None

    def test_full_panel_is_interpretable(self):
        result = analyse(FULL_WILDTYPE)
        assert result["summary"]["nmc_interpretable"] is True
        assert result["summary"]["nmc_coverage_pct"] == 100
        assert result["summary"]["net_methylation_capacity"] == 100
        assert result["summary"]["bh4_axis_capacity"] == 100

    def test_mthfr_assessed_but_mtrr_missing_is_flagged(self):
        """BH4 = MTHFR activity x MTRR modifier. With MTRR absent the modifier defaults to
        1.0, which is the most favourable value, so the report must say it was not applied."""
        genotypes = {k: v for k, v in FULL_WILDTYPE.items() if k != "rs1801394"}
        genotypes["rs1801133"] = "AA"  # C677T homozygous on the forward strand
        result = analyse(genotypes)
        assert result["summary"]["bh4_mtrr_modifier_assessed"] is False
        assert result["summary"]["bh4_axis_capacity"] == 30

    def test_no_call_genotypes_are_not_wildtype(self):
        """'--' is a no-call in a 23andMe file."""
        genotypes = dict(FULL_WILDTYPE)
        genotypes["rs1801133"] = "--"
        genotypes["rs1801131"] = "--"
        # parse_genotype_file drops no-calls; analyse must then report MTHFR unassessed.
        parsed = {k: v for k, v in genotypes.items() if v != "--"}
        result = analyse(parsed)
        assert result["gene_results"]["rs1801133"]["status"] == "not_assessed"
        assert result["summary"]["mthfr_combined_activity"] is None

    def test_report_states_not_assessed_rather_than_normal(self, tmp_path):
        path = write_genotypes(tmp_path / "partial.txt", {"rs4680": "GG"})
        out = tmp_path / "out"
        assert run_cli(["--input", str(path), "--output", str(out)]).returncode == 0
        report = (out / "report.md").read_text()
        assert "Not assessed" in report
        assert "NORMAL - Within Normal Range" not in report
        assert "not interpretable" in report.lower()


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

class TestParsing:
    def test_no_call_markers_are_dropped(self, tmp_path):
        path = tmp_path / "g.txt"
        path.write_text(HEADER + "\nrs1801133\t1\t1000\t--\nrs4680\t22\t2000\tGG\n")
        parsed = mc.parse_genotype_file(path)
        assert "rs1801133" not in parsed and parsed["rs4680"] == "GG"

    def test_five_column_ancestry_format_is_joined(self, tmp_path):
        """AncestryDNA writes the two alleles in separate columns."""
        path = tmp_path / "g.txt"
        path.write_text("rsid\tchromosome\tposition\tallele1\tallele2\n"
                        "rs1801133\t1\t11856378\tA\tG\n")
        assert mc.parse_genotype_file(path)["rs1801133"] == "AG"

    def test_half_calls_are_not_treated_as_heterozygous(self, tmp_path):
        """A single-allele call at an autosomal SNP is a half-call: one allele is unknown.
        Counting it as one risk allele invents a heterozygote."""
        path = tmp_path / "g.txt"
        path.write_text(HEADER + "\nrs1801133\t1\t1000\tA\n")
        parsed = mc.parse_genotype_file(path)
        assert "rs1801133" not in parsed, "a half-call must not enter the analysis"

    def test_unknown_rsids_are_ignored_without_crashing(self, tmp_path):
        path = tmp_path / "g.txt"
        path.write_text(HEADER + "\ni5000940\t1\t1000\tAG\nrs9999999999\t1\t1\tAA\n"
                        + "rs4680\t22\t2000\tGG\n")
        assert set(mc.parse_genotype_file(path)) == {"rs9999999999", "rs4680"}

    def test_empty_file_yields_no_genotypes(self, tmp_path):
        path = tmp_path / "g.txt"
        path.write_text("# only a comment\n")
        assert mc.parse_genotype_file(path) == {}

    @settings(max_examples=100, deadline=None)
    @given(a1=st.sampled_from("ACGT"), a2=st.sampled_from("ACGT"))
    def test_risk_allele_count_is_order_independent(self, a1, a2):
        for rsid, entry in mc.PANEL.items():
            assert (mc.count_risk_alleles(a1 + a2, entry["risk_allele"], entry)
                    == mc.count_risk_alleles(a2 + a1, entry["risk_allele"], entry))

    @settings(max_examples=100, deadline=None)
    @given(a1=st.sampled_from("ACGT"), a2=st.sampled_from("ACGT"))
    def test_risk_allele_count_is_bounded(self, a1, a2):
        for rsid, entry in mc.PANEL.items():
            assert 0 <= mc.count_risk_alleles(a1 + a2, entry["risk_allele"], entry) <= 2


# --------------------------------------------------------------------------
# Empty / abstention behaviour end to end
# --------------------------------------------------------------------------

class TestEmptyInput:
    def test_a_file_with_no_panel_snps_abstains(self, tmp_path):
        path = tmp_path / "g.txt"
        path.write_text(HEADER + "\nrs9999999999\t1\t1000\tAG\n")
        out = tmp_path / "out"
        proc = run_cli(["--input", str(path), "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        result = json.loads((out / "result.json").read_text())
        assert result["summary"]["net_methylation_capacity"] is None
        assert result["summary"]["nmc_coverage_pct"] == 0
        assert result["summary"]["bh4_axis_capacity"] is None
        report = (out / "report.md").read_text().lower()
        assert "no panel snps" in report or "not assessed" in report

    def test_missing_input_file_exits_nonzero(self, tmp_path):
        proc = run_cli(["--input", str(tmp_path / "nope.txt"), "--output", str(tmp_path / "o")])
        assert proc.returncode != 0 and "not found" in proc.stderr.lower()


# --------------------------------------------------------------------------
# Output contract
# --------------------------------------------------------------------------

class TestOutputContract:
    def test_demo_writes_every_documented_artifact(self, tmp_path):
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        for name in ("report.md", "result.json", "reproducibility/commands.sh",
                     "reproducibility/environment.yml", "reproducibility/checksums.sha256"):
            assert (tmp_path / name).is_file(), f"missing {name}"

    def test_commands_sh_is_portable(self, tmp_path):
        """AGENTS.md: write_portable_commands_sh, so a copied bundle replays anywhere."""
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        commands = (tmp_path / "reproducibility" / "commands.sh").read_text()
        assert "CLAWBIO_ROOT" in commands and "$OUTPUT_DIR" in commands
        assert str(SKILL_DIR) not in commands

    def test_version_comes_from_skill_md(self, tmp_path):
        import re
        manifest = re.search(r"version:\s*['\"]?([0-9.]+)", (SKILL_DIR / "SKILL.md").read_text())
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        result = json.loads((tmp_path / "result.json").read_text())
        assert manifest[1] in result["metadata"]["tool"]

    def test_outputs_do_not_record_the_input_absolute_path(self, tmp_path):
        path = write_genotypes(tmp_path / "patient_raw.txt", FULL_WILDTYPE)
        out = tmp_path / "out"
        assert run_cli(["--input", str(path), "--output", str(out)]).returncode == 0
        for name in ("report.md", "result.json"):
            assert str(tmp_path) not in (out / name).read_text()

    def test_demo_report_flags_compound_heterozygosity(self, tmp_path):
        """demo_input.txt is a C677T/A1298C compound heterozygote by design."""
        assert run_cli(["--demo", "--output", str(tmp_path)]).returncode == 0
        result = json.loads((tmp_path / "result.json").read_text())
        assert result["summary"]["mthfr_compound_heterozygous"] is True
        assert "compound" in (tmp_path / "report.md").read_text().lower()


class TestC677tIsRequired:
    """C677T is the thermolabile variant every combined MTHFR estimate rests on
    (Frosst et al. 1995, doi:10.1038/ng0595-111), and the compound-heterozygosity logic
    needs both SNPs, so A1298C alone cannot stand in for MTHFR."""

    def test_no_call_at_c677t_yields_no_mthfr_estimate(self):
        genotypes = {k: v for k, v in FULL_WILDTYPE.items() if k != "rs1801133"}
        result = analyse(genotypes)
        summary = result["summary"]
        assert summary["mthfr_c677t_assessed"] is False
        assert summary["mthfr_combined_activity"] is None
        assert summary["bh4_axis_capacity"] is None
        assert summary["mthfr_compound_heterozygous"] is None
        assert summary["nmc_interpretable"] is False

    def test_c677t_without_a1298c_is_reported_as_a_partial_estimate(self):
        genotypes = {k: v for k, v in FULL_WILDTYPE.items() if k != "rs1801131"}
        genotypes["rs1801133"] = "AG"   # C677T heterozygous on the forward strand
        summary = analyse(genotypes)["summary"]
        assert summary["mthfr_estimate_partial"] is True
        assert summary["mthfr_combined_activity"] == 65   # C677T het only, Frosst 1995
        assert summary["mthfr_compound_heterozygous"] is None

    def test_report_names_the_unresolved_c677t(self, tmp_path):
        genotypes = {k: v for k, v in FULL_WILDTYPE.items() if k != "rs1801133"}
        path = write_genotypes(tmp_path / "g.txt", genotypes)
        out = tmp_path / "out"
        assert run_cli(["--input", str(path), "--output", str(out)]).returncode == 0
        report = (out / "report.md").read_text()
        assert "rs1801133" in report and "unknown, not negative" in report
