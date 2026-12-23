"""Tests for archaic_introgression.py -- 24 tests across 10 test classes."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from inline_snapshot import snapshot

from clawbio.common import demo_runner

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import archaic_introgression as ai

SKILL_DIR = Path(__file__).resolve().parent.parent
DEMO_MODERN = SKILL_DIR / "examples" / "demo_modern.vcf"
DEMO_ARCHAIC = SKILL_DIR / "examples" / "demo_archaic.vcf"


# -----------------------------------------------------------------------
# TestToolDiscovery (4 tests)
# -----------------------------------------------------------------------


class TestToolDiscovery:
    """Test find_tool() and list_available_methods()."""

    def test_find_tool_nonexistent(self):
        """A tool that does not exist returns None."""
        assert ai.find_tool("definitely_not_a_real_tool_xyz") is None

    def test_find_tool_returns_string_or_none(self):
        """find_tool always returns str or None."""
        result = ai.find_tool("python3")
        assert result is None or isinstance(result, str)

    def test_find_tool_sprime_jar_missing(self):
        """When SPRIME_JAR points to a nonexistent file and sprime not on PATH."""
        with patch.object(ai, "SPRIME_JAR", "/nonexistent/sprime.jar"):
            with patch("shutil.which", return_value=None):
                assert ai.find_tool("sprime") is None

    def test_list_available_methods_always_has_fallback(self):
        """list_available_methods includes ibdmix_fallback when no binary exists."""
        with patch("shutil.which", return_value=None):
            with patch.object(ai, "SPRIME_JAR", "/nonexistent/sprime.jar"):
                methods = ai.list_available_methods()
                assert "ibdmix_fallback" in methods


# -----------------------------------------------------------------------
# TestVCFParsing (5 tests)
# -----------------------------------------------------------------------


class TestVCFParsing:
    """Test VCF parsing functions."""

    def test_parse_vcf_samples_modern(self):
        """Modern VCF has 3 samples."""
        samples = ai.parse_vcf_samples(DEMO_MODERN)
        assert samples == ["SAMPLE01", "SAMPLE02", "SAMPLE03"]

    def test_parse_vcf_samples_archaic(self):
        """Archaic VCF has 1 sample."""
        samples = ai.parse_vcf_samples(DEMO_ARCHAIC)
        assert samples == ["NEANDERTAL"]

    def test_parse_vcf_variants_count(self):
        """Demo VCF has 10 variants."""
        variants = ai.parse_vcf_variants(DEMO_MODERN)
        assert len(variants) == 10

    def test_parse_vcf_variants_fields(self):
        """Variant records contain expected fields."""
        variants = ai.parse_vcf_variants(DEMO_MODERN)
        first = variants[0]
        assert first["chrom"] == "chr22"
        assert first["pos"] == "16050075"
        assert first["ref"] == "A"
        assert first["alt"] == "G"
        assert "AA=A" in first["info"]

    def test_parse_vcf_genotypes_shape(self):
        """Genotype array has shape (3 samples, 10 variants)."""
        genos = ai.parse_vcf_genotypes(DEMO_MODERN)
        assert genos.shape == (3, 10)


# -----------------------------------------------------------------------
# TestSharedVariants (2 tests)
# -----------------------------------------------------------------------


class TestSharedVariants:
    """Test shared position detection."""

    def test_shared_positions_count(self):
        """All 10 positions are shared between modern and archaic demo VCFs."""
        shared = ai.get_shared_positions(DEMO_MODERN, DEMO_ARCHAIC)
        assert len(shared) == 10

    def test_shared_positions_sorted(self):
        """Shared positions are sorted numerically."""
        shared = ai.get_shared_positions(DEMO_MODERN, DEMO_ARCHAIC)
        assert shared == sorted(shared)


# -----------------------------------------------------------------------
# TestIBDmixRunner (2 tests)
# -----------------------------------------------------------------------


class TestIBDmixRunner:
    """Test IBDmix runner (pure-Python fallback)."""

    def test_run_ibdmix_returns_segments(self, tmp_path):
        """run_ibdmix returns a list of IntrogressionSegment objects."""
        segments = ai.run_ibdmix(DEMO_MODERN, DEMO_ARCHAIC, tmp_path, lod_threshold=1.0)
        assert isinstance(segments, list)
        for seg in segments:
            assert isinstance(seg, ai.IntrogressionSegment)

    def test_run_ibdmix_with_sample_filter(self, tmp_path):
        """Filtering to one sample returns segments only for that sample."""
        segments = ai.run_ibdmix(
            DEMO_MODERN, DEMO_ARCHAIC, tmp_path,
            lod_threshold=1.0, samples=["SAMPLE01"]
        )
        for seg in segments:
            assert seg.sample == "SAMPLE01"


# -----------------------------------------------------------------------
# TestOtherMethods (2 tests)
# -----------------------------------------------------------------------


class TestOtherMethods:
    """Sprime and hmmix were once accepted and answered with relabelled fallback output.

    Neither takes an archaic genome (their READMEs: Sprime needs gt=, outgroup= and map=;
    hmmix needs create_outgroup, create_ingroup, train and decode), so the skill refuses.
    """

    @pytest.mark.parametrize("method", ["sprime", "hmmix"])
    def test_refused_with_reason_and_no_output(self, tmp_path, capsys, method):
        assert ai.main(["--demo", "--method", method, "--output", str(tmp_path / "o")]) == 1
        assert f"does not run {method}" in capsys.readouterr().err
        assert not (tmp_path / "o").exists()


# -----------------------------------------------------------------------
# TestIntrogressionSegment (3 tests)
# -----------------------------------------------------------------------


class TestIntrogressionSegment:
    """Test IntrogressionSegment dataclass."""

    def test_length_property(self):
        """Length is end - start."""
        seg = ai.IntrogressionSegment(
            sample="S1", chrom="chr1", start=1000, end=2000,
            score=3.5, num_variants=5,
        )
        assert seg.length == 1000

    def test_to_dict_includes_length(self):
        """to_dict() includes the computed length field."""
        seg = ai.IntrogressionSegment(
            sample="S1", chrom="chr1", start=1000, end=2000,
            score=3.5, num_variants=5,
        )
        d = seg.to_dict()
        assert d["length"] == 1000
        assert d["sample"] == "S1"
        assert d["chrom"] == "chr1"

    def test_to_bed_format(self):
        """to_bed() returns a valid BED line with 0-based start."""
        seg = ai.IntrogressionSegment(
            sample="S1", chrom="chr1", start=1000, end=2000,
            score=3.5, num_variants=5,
        )
        bed = seg.to_bed()
        fields = bed.split("\t")
        assert fields[0] == "chr1"
        assert fields[1] == "999"  # 0-based
        assert fields[2] == "2000"
        assert fields[3] == "S1"
        assert fields[4] == "3.50"


# -----------------------------------------------------------------------
# TestSummaryStats (1 test)
# -----------------------------------------------------------------------


class TestSummaryStats:
    """Test compute_summary()."""

    def test_summary_from_segments(self):
        """Summary computes correct per-sample statistics."""
        segments = [
            ai.IntrogressionSegment(
                sample="S1", chrom="chr1", start=1000, end=2000,
                score=4.0, num_variants=5,
            ),
            ai.IntrogressionSegment(
                sample="S1", chrom="chr1", start=3000, end=5000,
                score=6.0, num_variants=8,
            ),
            ai.IntrogressionSegment(
                sample="S2", chrom="chr1", start=1000, end=1500,
                score=3.5, num_variants=3,
            ),
        ]
        summary = ai.compute_summary(segments)
        assert summary["S1"]["total_segments"] == 2
        assert summary["S1"]["total_length_bp"] == 3000
        assert summary["S1"]["mean_segment_length"] == 1500.0
        assert summary["S2"]["total_segments"] == 1
        assert summary["S2"]["total_length_bp"] == 500


# -----------------------------------------------------------------------
# TestCLI (3 tests)
# -----------------------------------------------------------------------


class TestCLI:
    """Test CLI entry point."""

    def test_demo_mode(self, tmp_path):
        """--demo runs successfully and writes output files."""
        outdir = tmp_path / "demo_out"
        rc = ai.main(["--demo", "--output", str(outdir)])
        assert rc == 0
        assert (outdir / "introgression_results.json").exists()
        assert (outdir / "segments.bed").exists()

    def test_demo_json_structure(self, tmp_path):
        """Demo JSON output has expected structure."""
        outdir = tmp_path / "demo_json"
        ai.main(["--demo", "--output", str(outdir)])
        with open(outdir / "introgression_results.json") as fh:
            data = json.load(fh)
        assert "method" in data
        assert "segments" in data
        assert "summary" in data
        assert "lod_threshold" in data
        assert "num_samples" in data

    def test_demo_writes_verifiable_repro_bundle(self, tmp_path):
        """--demo writes commands.sh, environment.yml and checksums that verify."""
        import hashlib

        outdir = tmp_path / "demo_repro"
        assert ai.main(["--demo", "--output", str(outdir)]) == 0
        repro = outdir / "reproducibility"
        for name in ("commands.sh", "environment.yml", "checksums.sha256"):
            assert (repro / name).exists(), name

        commands = (repro / "commands.sh").read_text()
        assert "python skills/archaic-introgression/archaic_introgression.py" in commands
        assert "--demo" in commands
        assert str(SKILL_DIR) not in commands
        assert "numpy" in (repro / "environment.yml").read_text()

        lines = (repro / "checksums.sha256").read_text().splitlines()
        labels = {line.split("  ", 1)[1] for line in lines}
        assert {"introgression_results.json", "segments.bed",
                "reproducibility/environment.yml"} <= labels
        for line in lines:
            digest, label = line.split("  ", 1)
            target = outdir / label
            assert target.resolve().is_relative_to(outdir.resolve()), label
            assert hashlib.sha256(target.read_bytes()).hexdigest() == digest, label

    def test_missing_input_returns_error(self):
        """Missing --input without --demo causes an error."""
        with pytest.raises(SystemExit):
            ai.main(["--archaic", "foo.vcf"])


# -----------------------------------------------------------------------
# TestEdgeCases (2 tests)
# -----------------------------------------------------------------------


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_vcf(self, tmp_path):
        """A VCF with only a header returns no samples."""
        empty_vcf = tmp_path / "empty.vcf"
        empty_vcf.write_text(
            "##fileformat=VCFv4.1\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\n"
        )
        samples = ai.parse_vcf_samples(empty_vcf)
        assert samples == []

    def test_genotypes_missing_values(self, tmp_path):
        """Missing genotypes (./.) are encoded as -1."""
        vcf = tmp_path / "missing.vcf"
        vcf.write_text(
            "##fileformat=VCFv4.1\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
            "chr1\t100\t.\tA\tG\t100\tPASS\t.\tGT\t./.\n"
        )
        genos = ai.parse_vcf_genotypes(vcf)
        assert genos.shape == (1, 1)
        assert genos[0, 0] == -1


# ── Demo output snapshot ──────────────────────────────────────────────────────
# Fails when a code change alters any demo number. If the change is intended,
# run `pytest skills/archaic-introgression/tests --inline-snapshot=fix`; it rewrites the
# snapshot() values below, and the PR diff shows which numbers moved.

@pytest.mark.demo_snapshot
def test_demo_output_matches_snapshot(tmp_path):
    assert demo_runner.demo_outputs("archaic-introgression", tmp_path) == snapshot({'introgression_results.json': """\
{
  "method": "ibdmix",
  "implementation": "clawbio-python",
  "lod_threshold": 4.0,
  "min_length_bp": 50000,
  "archaic_sample": "SYNTHETIC_NEANDERTHAL",
  "archaic_source": "Neanderthal",
  "panel_size": 20,
  "num_samples": 20,
  "chromosomes": [
    "22"
  ],
  "sites": {
    "shared_sites": 500,
    "archaic_only_sites": 10,
    "modern_only_sites": 0,
    "ref_mismatch": 0,
    "alt_mismatch": 0,
    "not_biallelic_snv": 0,
    "not_autosomal": 0
  },
  "segments_below_min_length": 0,
  "segments": [
    {
      "sample": "P03",
      "chrom": "22",
      "start": 17011477,
      "end": 17199343,
      "archaic_source": "Neanderthal",
      "method": "ibdmix",
      "score": 27.5835,
      "num_variants": 56,
      "length": 187866
    },
    {
      "sample": "P11",
      "chrom": "22",
      "start": 16986320,
      "end": 17199343,
      "archaic_source": "Neanderthal",
      "method": "ibdmix",
      "score": 29.7417,
      "num_variants": 68,
      "length": 213023
    },
    {
      "sample": "P17",
      "chrom": "22",
      "start": 16956710,
      "end": 17231201,
      "archaic_source": "Neanderthal",
      "method": "ibdmix",
      "score": 30.1439,
      "num_variants": 84,
      "length": 274491
    }
  ],
  "summary": {
    "P01": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P02": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P03": {
      "total_segments": 1,
      "total_length_bp": 187866,
      "mean_segment_length": 187866.0,
      "mean_score": 27.5835
    },
    "P04": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P05": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P06": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P07": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P08": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P09": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P10": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P11": {
      "total_segments": 1,
      "total_length_bp": 213023,
      "mean_segment_length": 213023.0,
      "mean_score": 29.7417
    },
    "P12": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P13": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P14": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P15": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P16": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P17": {
      "total_segments": 1,
      "total_length_bp": 274491,
      "mean_segment_length": 274491.0,
      "mean_score": 30.1439
    },
    "P18": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P19": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    },
    "P20": {
      "total_segments": 0,
      "total_length_bp": 0,
      "mean_segment_length": 0.0,
      "mean_score": 0.0
    }
  }
}
""", 'report.md': """\
# Archaic Introgression Report

**Date**: <TIMESTAMP> UTC
**Skill**: archaic-introgression
**Version**: 0.2.0
**Archaic reference**: SYNTHETIC_NEANDERTHAL (Neanderthal)
**Panel**: 20 modern samples, 20 reported
**Chromosomes**: 22
**Cutoffs**: LOD >= 4, length >= 50,000 bp
**Input files**:
- `synthetic_modern.vcf`: `70dcd5fe4ec197d5e08f99835050ac89c6af6857c13d304b1f0547022a588f07`
- `synthetic_archaic.vcf`: `a1b10d8ab6abecb37f65dd0e9ec1c486582f77a4e1e2e8537a89af664eb77acb`

---

## Segments per person

| Sample | Segments | Total length (kb) | Mean LOD |
|---|---:|---:|---:|
| P01 | 0 | 0.0 | 0.00 |
| P02 | 0 | 0.0 | 0.00 |
| P03 | 1 | 187.9 | 27.58 |
| P04 | 0 | 0.0 | 0.00 |
| P05 | 0 | 0.0 | 0.00 |
| P06 | 0 | 0.0 | 0.00 |
| P07 | 0 | 0.0 | 0.00 |
| P08 | 0 | 0.0 | 0.00 |
| P09 | 0 | 0.0 | 0.00 |
| P10 | 0 | 0.0 | 0.00 |
| P11 | 1 | 213.0 | 29.74 |
| P12 | 0 | 0.0 | 0.00 |
| P13 | 0 | 0.0 | 0.00 |
| P14 | 0 | 0.0 | 0.00 |
| P15 | 0 | 0.0 | 0.00 |
| P16 | 0 | 0.0 | 0.00 |
| P17 | 1 | 274.5 | 30.14 |
| P18 | 0 | 0.0 | 0.00 |
| P19 | 0 | 0.0 | 0.00 |
| P20 | 0 | 0.0 | 0.00 |

## Segments

| Sample | Chromosome | Start | End | Length (kb) | LOD | Supporting sites |
|---|---|---:|---:|---:|---:|---:|
| P03 | 22 | 17011477 | 17199343 | 187.9 | 27.58 | 56 |
| P11 | 22 | 16986320 | 17199343 | 213.0 | 29.74 | 68 |
| P17 | 22 | 16956710 | 17231201 | 274.5 | 30.14 | 84 |

## Sites

500 sites matched on chromosome, position, REF and ALT. 10 archaic variants were
absent from the modern file and were counted as homozygous reference in everyone, which is right for whole-genome
data and wrong for array or exome data. Left out: 0 with a different REF, 0 with a different
ALT, 0 that are not biallelic SNVs and 0 not on chromosomes 1 to 22.

## How to read this

- A segment is a stretch where the person's genotypes fit sharing a haplotype with SYNTHETIC_NEANDERTHAL better than
  they fit the allele frequencies in this panel. LOD 4 means 10,000 to 1 under that model.
- Totals cover only the chromosomes and sites in these files. They are **not** a percentage of the genome.
- Neanderthals and Denisovans share ancestry, so one archaic genome alone cannot tell which of them a segment came from.
- No CpG, segmental duplication or accessibility mask was applied, unlike the published analysis.
- A segment says nothing about health or traits.

## Method

IBDmix (Chen et al. 2020, Cell 180:677-687), Python implementation. Archaic error 0.01, modern error up to
0.002, allele frequencies from this panel. The published analysis used LOD >= 4 and length >= 50 kb.

---

## Disclaimer

*ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.*
""", 'segments.bed': """\
#chrom	start	end	sample	score
22	17011476	17199343	P03	27.58
22	16986319	17199343	P11	29.74
22	16956709	17231201	P17	30.14
"""})
