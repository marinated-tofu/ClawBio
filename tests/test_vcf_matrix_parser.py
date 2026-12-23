"""Regression tests for multi-allelic genotype dosages in parse_vcf_matrix."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from clawbio.common.parsers import parse_vcf_matrix


def test_parse_vcf_matrix_multi_allelic_dosages(tmp_path: Path) -> None:
    """Multi-allelic GT calls must yield alt-allele dosages in {-1, 0, 1, 2}."""
    vcf = tmp_path / "multiallelic.vcf"
    vcf.write_text(
        "\n".join(
            [
                "##fileformat=VCFv4.2",
                '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">',
                "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\tS2\tS3\tS4\tS5\tS6\tS7",
                # Bi-allelic and multi-allelic diploid calls (unphased and phased) + missing
                "chr20\t100\trs1\tA\tC,G\t.\tPASS\t.\tGT\t0/0\t0/1\t0/2\t1/2\t2/2\t0|2\t./.",
                # Haploid calls (e.g. chrX males): 0 -> 0, 1 -> 2, 2 -> 2, . -> -1
                "chrX\t200\trs2\tG\tA,T\t.\tPASS\t.\tGT\t0\t1\t2\t.\t0/.\t1|2\t2|2",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    samples, variant_ids, matrix = parse_vcf_matrix(vcf)

    assert samples == ["S1", "S2", "S3", "S4", "S5", "S6", "S7"]
    assert variant_ids == ["rs1", "rs2"]
    assert matrix.shape == (7, 2)

    # Column 0 (rs1): 0/0->0, 0/1->1, 0/2->1, 1/2->2, 2/2->2, 0|2->1, ./.->-1
    assert matrix[:, 0].tolist() == [0, 1, 1, 2, 2, 1, -1]
    # Column 1 (rs2): 0->0, 1->2, 2->2, .->-1, 0/.->-1, 1|2->2, 2|2->2
    assert matrix[:, 1].tolist() == [0, 2, 2, -1, -1, 2, 2]

    # Valid (non-missing) entries must stay strictly within [0, 2], so AF <= 1.0
    valid = matrix[matrix >= 0]
    assert int(np.max(valid)) <= 2
    assert int(np.min(valid)) >= 0


def _vcf(tmp_path: Path, *data_lines: str, samples: str = "S1\tS2") -> Path:
    vcf = tmp_path / "t.vcf"
    vcf.write_text(
        "\n".join(
            [
                "##fileformat=VCFv4.2",
                f"#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t{samples}",
                *data_lines,
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return vcf


def test_a_variant_short_of_sample_columns_is_refused(tmp_path: Path) -> None:
    """A ragged VCF loses a sample's genotypes without a word.

    The row is built from whatever columns the line has, and the header's
    sample list is never checked against it. With one variant and one sample
    column against a two-sample header, numpy accepted the 1x1 matrix and S2
    simply vanished: every downstream count, frequency and PCA ran on one
    sample while reporting two. With several variants of differing widths it
    raised numpy's own inhomogeneous-shape error instead, which names no
    variant.
    """
    vcf = _vcf(tmp_path, "chr1\t100\trs1\tA\tG\t.\tPASS\t.\tGT\t0/1")
    with pytest.raises(ValueError, match=r"rs1.*2 samples.*1 genotype"):
        parse_vcf_matrix(vcf)


def test_a_variant_with_extra_sample_columns_is_refused(tmp_path: Path) -> None:
    """The other direction: more genotype columns than the header declares."""
    vcf = _vcf(tmp_path, "chr1\t100\trs1\tA\tG\t.\tPASS\t.\tGT\t0/1\t0/0\t1/1")
    with pytest.raises(ValueError, match=r"rs1.*2 samples.*3 genotype"):
        parse_vcf_matrix(vcf)


def test_a_truncated_data_line_is_refused_by_name(tmp_path: Path) -> None:
    """A line with no FORMAT column raised a bare IndexError from parts[8]."""
    vcf = _vcf(tmp_path, "chr1\t100\trs1\tA\tG")
    with pytest.raises(ValueError, match=r"rs1.*at least 10"):
        parse_vcf_matrix(vcf)


def test_a_genotype_that_is_not_an_allele_index_is_refused(tmp_path: Path) -> None:
    """GT holds allele indices, not bases; 'A/G' raised int()'s own ValueError."""
    vcf = _vcf(tmp_path, "chr1\t100\trs1\tA\tG\t.\tPASS\t.\tGT\tA/G\t0/1")
    with pytest.raises(ValueError, match=r"rs1.*S1.*A/G"):
        parse_vcf_matrix(vcf)


def test_a_repeated_sample_id_is_refused(tmp_path: Path) -> None:
    """Two columns under one name make every per-sample result ambiguous."""
    vcf = _vcf(
        tmp_path,
        "chr1\t100\trs1\tA\tG\t.\tPASS\t.\tGT\t0/1\t1/1",
        samples="S1\tS1",
    )
    with pytest.raises(ValueError, match=r"S1"):
        parse_vcf_matrix(vcf)


def test_well_formed_input_is_still_parsed(tmp_path: Path) -> None:
    """The guards must not cost the parser anything it used to accept."""
    vcf = _vcf(
        tmp_path,
        "chr1\t100\trs1\tA\tG\t.\tPASS\t.\tGT:DP\t0/1:30\t1/1:28",
        "chr1\t200\t.\tC\tT\t.\tPASS\t.\tGT:DP\t./.:0\t0/0:31",
    )
    samples, variant_ids, matrix = parse_vcf_matrix(vcf)
    assert samples == ["S1", "S2"]
    assert variant_ids == ["rs1", "chr1:200"]
    assert matrix.tolist() == [[1, -1], [2, 0]]
