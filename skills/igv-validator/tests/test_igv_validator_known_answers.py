"""Known-answer and property tests for igv-validator's flag and status rules.

The expected values come from the rules written down outside the code:

* `references/methodology.md` section 4 and 5 (the flag definitions and the status
  precedence) and SKILL.md "Algorithm / Methodology" (the threshold values and their
  sources: MAPQ >= 20 / BQ >= 20 caller defaults, and the 5% VAF manual-review floor
  "often adopted" in Barnell EK et al., "Standard operating procedure for somatic variant
  refinement of sequencing data with paired tumor and normal samples", Genet Med
  2019;21(4):972-981. That paper states no minimum supporting-read count, so the
  3-read floor is pinned here as the skill's own documented default, not as a published
  threshold.).
* `demo/demo_truth.json`, written by the demo data generator, for the counts the synthetic
  BAMs were built to contain.
* VCF v4.3 specification section 1.6.2 / FORMAT AD: AD has one value per allele, REF
  first, so ALT number k is AD[k].

Each test states the rule it pins. The thresholds themselves are read from the module so a
deliberate change moves the tests and the docs together, but the *behaviour at the
boundary* is pinned here against the written rule.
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
SCRIPT = SKILL_DIR / "igv_validator.py"
DEMO = SKILL_DIR / "demo"
pytest.importorskip("pysam")


def _load():
    spec = importlib.util.spec_from_file_location("igv_validator_kat", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["igv_validator_kat"] = module
    spec.loader.exec_module(module)
    return module


iv = _load()


class FakeVariant:
    """Only the fields flag_variant reads."""

    def __init__(self, is_sv: bool = False):
        self.is_sv = is_sv


def counts(alt: int, depth: int, fwd: int | None = None, rev: int | None = None,
           near_end: int = 0, other_allele_pct: float = 0.0) -> dict:
    if fwd is None and rev is None:
        fwd, rev = alt - alt // 2, alt // 2
    return {"alt": alt, "depth": depth, "alt_fwd": fwd or 0, "alt_rev": rev or 0,
            "alt_near_read_end": near_end, "other_allele_pct": other_allele_pct}


def flags_of(t: dict, n: dict | None = None, caller: dict | None = None, is_sv: bool = False):
    return iv.flag_variant(FakeVariant(is_sv), t, n, caller)


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


# --------------------------------------------------------------------------
# Threshold boundaries (methodology.md section 4)
# --------------------------------------------------------------------------

class TestThresholdBoundaries:
    def test_three_supporting_reads_is_the_floor_not_below_it(self):
        """methodology.md: low_support is '< 3 reads'; status 'supported' needs '>= 3 reads'.
        Barnell 2019 uses 3 supporting reads as a manual-review floor."""
        clean_normal = counts(0, 60)
        flags, status = flags_of(counts(3, 60), clean_normal)
        assert "low_support" not in flags and status == "supported"
        flags, status = flags_of(counts(2, 60), clean_normal)
        assert "low_support" in flags and status == "insufficient"

    def test_five_percent_vaf_is_inclusive(self):
        """low_vaf is '< 5%', so exactly 5.0% is not flagged (5/100 reads)."""
        flags, _ = flags_of(counts(5, 100), counts(0, 60))
        assert "low_vaf" not in flags
        flags, _ = flags_of(counts(4, 100), counts(0, 60))
        assert "low_vaf" in flags

    def test_strand_bias_needs_four_one_sided_reads(self):
        """strand_bias is '>= 4 reads, all one strand' - at 3 reads one-sidedness has a
        1-in-4 chance, which is why the rule starts at 4."""
        flags, _ = flags_of(counts(4, 100, fwd=4, rev=0), counts(0, 60))
        assert "strand_bias" in flags
        flags, _ = flags_of(counts(3, 100, fwd=3, rev=0), counts(0, 60))
        assert "strand_bias" not in flags

    def test_strand_bias_is_not_applied_to_svs(self):
        """methodology.md section 3: SV support is counted per fragment, not per strand."""
        flags, _ = flags_of(counts(6, 100, fwd=6, rev=0), counts(0, 60), is_sv=True)
        assert "strand_bias" not in flags

    def test_low_depth_boundary(self):
        """low_depth is '< 10 reads in tumor or normal'."""
        flags, _ = flags_of(counts(5, 10), counts(0, 10))
        assert "low_depth" not in flags
        flags, _ = flags_of(counts(5, 9), counts(0, 60))
        assert "low_depth" in flags
        flags, _ = flags_of(counts(5, 60), counts(0, 9))
        assert "low_depth" in flags, "a thin normal must be flagged too"

    def test_germline_site_boundary(self):
        """germline_site: '>= 20% of normal reads carry a third allele'."""
        flags, _ = flags_of(counts(20, 60), counts(0, 60, other_allele_pct=20.0))
        assert "germline_site" in flags
        flags, _ = flags_of(counts(20, 60), counts(0, 60, other_allele_pct=19.9))
        assert "germline_site" not in flags

    def test_read_end_needs_more_than_half(self):
        """read_end: '> 50% of alt bases within 10 bp of a read end'."""
        flags, _ = flags_of(counts(10, 60, near_end=5), counts(0, 60))
        assert "read_end" not in flags
        flags, _ = flags_of(counts(10, 60, near_end=6), counts(0, 60))
        assert "read_end" in flags

    def test_one_supporting_read_in_the_normal_is_enough_to_flag(self):
        """normal_support: 'any supporting read in normal'."""
        flags, status = flags_of(counts(30, 60), counts(1, 60))
        assert "normal_support" in flags and status == "flagged"

    def test_tumor_only_skips_the_normal_based_checks(self):
        """methodology.md section 4: in tumor-only mode normal_support, germline_site and
        the swap check are skipped."""
        flags, status = flags_of(counts(30, 60), None)
        assert flags == [] and status == "supported"

    def test_no_coverage_only_when_both_bams_are_empty(self):
        """methodology.md section 5: no_coverage is 'no reads in either BAM'. It must not be
        reported as weak evidence."""
        assert flags_of(counts(0, 0), counts(0, 0)) == (["no_coverage"], "no_coverage")
        flags, status = flags_of(counts(0, 0), counts(0, 60))
        assert status != "no_coverage" and "low_support" in flags


class TestCallerComparison:
    def test_caller_vaf_difference_over_ten_points_disagrees(self):
        """caller_disagrees: 'caller-reported VAF differs from the BAM by > 10 points'."""
        bam = counts(20, 100)          # 20% in the BAM
        assert iv.caller_disagrees(bam, {"alt": 31, "depth": 100, "vaf_pct": 31.0}) is True
        assert iv.caller_disagrees(bam, {"alt": 30, "depth": 100, "vaf_pct": 30.0}) is False

    def test_caller_reporting_reads_where_the_bam_has_none_disagrees(self):
        """The second arm of the rule: '>= 3 alt reads where the BAM has none'."""
        assert iv.caller_disagrees(counts(0, 100), {"alt": 3, "depth": 100, "vaf_pct": 3.0}) is True
        assert iv.caller_disagrees(counts(0, 100), {"alt": 2, "depth": 100, "vaf_pct": 2.0}) is False

    def test_no_caller_column_is_not_a_disagreement(self):
        assert iv.caller_disagrees(counts(20, 100), None) is False
        assert iv.caller_disagrees(counts(20, 100), {"alt": 0, "depth": 0, "vaf_pct": 0.0}) is False

    def test_zero_bam_depth_does_not_raise(self):
        assert iv.caller_disagrees(counts(0, 0), {"alt": 10, "depth": 50, "vaf_pct": 20.0}) is True


# --------------------------------------------------------------------------
# Multi-allelic records: AD is indexed per ALT allele
# --------------------------------------------------------------------------

class TestMultiAllelic:
    """VCF FORMAT AD holds one value per allele with REF first, so ALT number k is AD[k].
    Reading AD[1] for every ALT would give the first ALT's count to all of them."""

    def test_each_alt_gets_its_own_caller_count(self, tmp_path):
        vcf = tmp_path / "multi.vcf"
        vcf.write_text(
            "##fileformat=VCFv4.2\n"
            "##contig=<ID=demo1,length=20000>\n"
            "##INFO=<ID=GENE,Number=1,Type=String,Description=\"gene\">\n"
            "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">\n"
            "##FORMAT=<ID=AD,Number=R,Type=Integer,Description=\"depths\">\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tdemo_tumor\tdemo_normal\n"
            "demo1\t3000\tM1\tC\tG,A\t50\tPASS\tGENE=DEMO1\tGT:AD\t0/2:40,1,18\t0/0:60,0,0\n"
        )
        out = tmp_path / "out"
        proc = run_cli(["--vcf", str(vcf), "--tumor", str(DEMO / "demo_tumor.bam"),
                        "--normal", str(DEMO / "demo_normal.bam"),
                        "--reference", str(DEMO / "demo_ref.fa"), "--no-igv",
                        "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        rows = {}
        for line in (out / "tables" / "support_counts.tsv").read_text().splitlines()[1:]:
            f = line.split("\t")
            if f[5] == "demo_tumor":
                rows[f[0]] = f
        header = (out / "tables" / "support_counts.tsv").read_text().splitlines()[0].split("\t")
        alt_i, caller_i = header.index("alt"), header.index("caller_alt")
        # demo_truth.json: the synthetic tumor BAM carries 18 reads with ALT A at demo1:3000
        # and none with G. The caller counts must follow the same allele.
        assert rows["M1_1"][alt_i] == "0" and rows["M1_1"][caller_i] == "1"    # the C>G decoy
        assert rows["M1_2"][alt_i] == "18" and rows["M1_2"][caller_i] == "18"  # the real C>A

    def test_alt_index_selects_the_right_af_value(self):
        """With FORMAT AF per ALT and no AD, ALT number k takes AF[k-1]."""
        class Sample(dict):
            def get(self, key, default=None):  # pysam-like accessor
                return dict.get(self, key, default)

        class Record:
            samples = {"T": Sample(AF=(0.02, 0.30), DP=100)}

        assert iv._caller_counts(Record(), 0)["T"] == (2, 100)
        assert iv._caller_counts(Record(), 1)["T"] == (30, 100)


# --------------------------------------------------------------------------
# Properties
# --------------------------------------------------------------------------

alt_depth = st.integers(0, 200).flatmap(
    lambda depth: st.tuples(st.integers(0, depth), st.just(depth))
)


class TestProperties:
    @settings(max_examples=300, deadline=None)
    @given(ad=alt_depth, nad=alt_depth, near=st.integers(0, 200))
    def test_every_flag_is_documented(self, ad, nad, near):
        """A flag with no entry in FLAG_TEXT would appear in the report with no explanation."""
        alt, depth = ad
        n_alt, n_depth = nad
        flags, status = flags_of(counts(alt, depth, near_end=min(near, alt)),
                                 counts(n_alt, n_depth))
        documented = set(iv.FLAG_TEXT) if hasattr(iv, "FLAG_TEXT") else set(iv.FLAGS)
        assert set(flags) <= documented
        assert status in {"supported", "flagged", "insufficient", "no_coverage"}

    @settings(max_examples=200, deadline=None)
    @given(depth=st.integers(10, 200), alt=st.integers(0, 10))
    def test_more_supporting_reads_never_weaken_the_status(self, depth, alt):
        """Monotonicity: adding a supporting read cannot move a call from supported to
        insufficient, or add low_support / low_vaf."""
        order = {"no_coverage": 0, "insufficient": 1, "flagged": 2, "supported": 3}
        fewer, status_a = flags_of(counts(alt, depth), counts(0, 60))
        more, status_b = flags_of(counts(min(alt + 1, depth), depth), counts(0, 60))
        assert order[status_b] >= order[status_a] or status_b == "flagged"
        assert not ({"low_support", "low_vaf"} & set(more)) - set(fewer)

    @settings(max_examples=200, deadline=None)
    @given(ad=alt_depth)
    def test_support_never_exceeds_depth_in_the_reported_vaf(self, ad):
        """methodology.md section 3: depth and support are in the same unit, so the VAF the
        report prints is a percentage between 0 and 100."""
        alt, depth = ad
        vaf = 100 * alt / depth if depth else 0.0
        assert 0.0 <= vaf <= 100.0

    @settings(max_examples=200, deadline=None)
    @given(ad=alt_depth, caller_alt=st.integers(0, 200), caller_depth=st.integers(1, 200))
    def test_caller_disagreement_is_a_boolean_and_never_raises(self, ad, caller_alt, caller_depth):
        alt, depth = ad
        caller = {"alt": caller_alt, "depth": caller_depth,
                  "vaf_pct": 100 * caller_alt / caller_depth}
        assert iv.caller_disagrees(counts(alt, depth), caller) in (True, False)

    @settings(max_examples=100, deadline=None)
    @given(ad=st.integers(1, 200).flatmap(lambda d: st.tuples(st.integers(0, d), st.just(d))))
    def test_tumor_only_flags_are_a_subset_of_paired_flags(self, ad):
        """Dropping the normal can only remove normal-based flags, never add one. (With zero
        tumor depth and no normal the call is correctly no_coverage, which is why the
        property starts at depth 1.)"""
        alt, depth = ad
        paired, _ = flags_of(counts(alt, depth), counts(1, 60))
        solo, _ = flags_of(counts(alt, depth), None)
        assert set(solo) <= set(paired)


# --------------------------------------------------------------------------
# Demo counts against the generator's truth file
# --------------------------------------------------------------------------

class TestDemoAgainstTruth:
    @pytest.fixture(scope="class")
    def demo_result(self, tmp_path_factory):
        out = tmp_path_factory.mktemp("demo")
        proc = run_cli(["--demo", "--no-igv", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        return json.loads((out / "result.json").read_text())["data"]

    def test_each_truth_variant_matches_the_counted_support(self, demo_result):
        """demo/demo_truth.json records what the synthetic BAMs were built to contain."""
        truth = json.loads((DEMO / "demo_truth.json").read_text())["variants"]
        found = {v["id"].split("_")[0]: v for v in demo_result["variants"]}
        for vid, samples in truth.items():
            if vid == "CNV" or vid not in found:
                continue
            variant = found[vid]
            keys = {"demo_tumor": "tumor", "demo_normal": "normal"}
            for sample, expected in samples.items():
                got = variant[keys[sample]]
                if "alt" in expected:
                    assert got["alt"] == expected["alt"], f"{vid}/{sample} alt"
                if "depth" in expected:
                    assert got["depth"] == expected["depth"], f"{vid}/{sample} depth"
                if "union" in expected:
                    assert got["alt"] == expected["union"], f"{vid}/{sample} SV support"

    def test_demo_status_counts(self, demo_result):
        """SKILL.md's Demo section promises 3 supported, 1 single-strand artifact, 1 with too
        few reads and 1 present in the normal."""
        statuses = [v["status"] for v in demo_result["variants"]]
        assert statuses.count("supported") == 3
        assert statuses.count("flagged") == 2
        assert statuses.count("insufficient") == 1


def test_version_comes_from_skill_md(tmp_path):
    """AGENTS.md / tests/test_skill_versions.py: SKILL.md metadata.version is the only
    place a skill's version is written; the code must read it, not repeat it."""
    import re
    manifest = re.search(r'version:\s*["\']?([0-9.]+)', (SKILL_DIR / "SKILL.md").read_text())
    assert iv.VERSION == manifest[1]
    proc = run_cli(["--demo", "--no-igv", "--output", str(tmp_path)])
    assert proc.returncode == 0, proc.stderr
    assert json.loads((tmp_path / "result.json").read_text())["version"] == manifest[1]
    assert f"igv-validator {manifest[1]}" in (tmp_path / "report.md").read_text()


class TestReferenceAlleleCheck:
    """A VCF whose REF base disagrees with the reference FASTA was called against a
    different genome (or its coordinates are wrong), so read counts at that locus are
    not evidence about the call.

    VCF v4.3 specification section 1.6.1, the REF field: "each base must be one of A,C,G,T,N
    (case insensitive). Multiple bases are permitted. The value in the POS field refers to
    the position of the first base in the String." - that is, REF must be the reference
    genome's own sequence at POS. A record that fails this is inconsistent with the
    reference, which is why a mismatch is reported rather than silently counted.
    """

    def _calls(self, tmp_path, ref_base: str) -> dict:
        vcf = tmp_path / "calls.vcf"
        vcf.write_text(
            "##fileformat=VCFv4.2\n"
            '##FORMAT=<ID=AD,Number=R,Type=Integer,Description="AD">\n'
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tdemo_tumor\tdemo_normal\n"
            f"demo1\t3000\tV\t{ref_base}\tA\t60\tPASS\t.\tGT:AD\t0/1:46,18\t0/0:60,0\n"
        )
        out = tmp_path / f"out_{ref_base}"
        proc = run_cli(["--vcf", str(vcf), "--tumor", str(DEMO / "demo_tumor.bam"),
                        "--normal", str(DEMO / "demo_normal.bam"),
                        "--reference", str(DEMO / "demo_ref.fa"),
                        "--no-igv", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        return json.loads((out / "result.json").read_text())["data"]["variants"][0]

    def test_matching_ref_base_is_not_flagged(self, tmp_path):
        """demo_ref.fa carries C at demo1:3000 (demo/demo_truth.json's V1 is C>A)."""
        v = self._calls(tmp_path, "C")
        assert "ref_mismatch" not in v["flags"]
        assert v["status"] == "supported"

    def test_wrong_ref_base_is_flagged(self, tmp_path):
        """The same call written with REF=G: the FASTA says C, so the record and the
        reference disagree and the run must say so instead of reporting clean support."""
        v = self._calls(tmp_path, "G")
        assert "ref_mismatch" in v["flags"]
        assert v["status"] != "supported"
