#!/usr/bin/env python3
"""Real-data pipeline for archaic introgression detection.

Supports EIGENSTRAT format (.ind/.snp/.geno) for modern genomes and
VCF for archaic reference panels. Handles both text and binary packed
EIGENSTRAT .geno files.
"""

from __future__ import annotations

import sys
from math import ceil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

# Sibling import: add parent dir to sys.path so archaic_introgression is importable
_parent = str(Path(__file__).resolve().parent)
if _parent not in sys.path:
    sys.path.insert(0, _parent)

from archaic_introgression import (  # noqa: E402
    PUBLISHED_LOD,
    ChromPanel,
    IntrogressionSegment,
    archaic_label,
    normalise_chrom,
    open_genetic_file,
    score_panel,
)

# ---------------------------------------------------------------------------
# EIGENSTRAT readers
# ---------------------------------------------------------------------------


def read_eigenstrat_ind(ind_path: str | Path) -> List[Dict[str, str]]:
    """Read an EIGENSTRAT .ind file.

    Each line: sample_name sex population
    Returns list of dicts with keys: name, sex, population.
    """
    ind_path = Path(ind_path)
    individuals: List[Dict[str, str]] = []
    with open(ind_path, "r") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) >= 3:
                individuals.append(
                    {"name": parts[0], "sex": parts[1], "population": parts[2]}
                )
            elif len(parts) == 2:
                individuals.append(
                    {"name": parts[0], "sex": parts[1], "population": "Unknown"}
                )
    return individuals


def read_eigenstrat_snp(
    snp_path: str | Path,
    chrom: Optional[str] = None,
) -> List[Dict[str, str]]:
    """Read an EIGENSTRAT .snp file.

    Each line: snp_id chrom genetic_pos physical_pos ref alt
    If chrom is provided, filter to that chromosome only.
    Returns list of dicts with keys: id, chrom, genetic_pos, physical_pos, ref, alt.
    """
    snp_path = Path(snp_path)
    snps: List[Dict[str, str]] = []
    with open(snp_path, "r") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 6:
                continue
            record = {
                "id": parts[0],
                "chrom": parts[1],
                "genetic_pos": parts[2],
                "physical_pos": parts[3],
                "ref": parts[4],
                "alt": parts[5],
            }
            if chrom is None or record["chrom"] == chrom:
                snps.append(record)
    return snps


def list_chromosomes(snp_path: str | Path) -> List[str]:
    """List unique chromosomes in a .snp file, in order of first appearance."""
    snp_path = Path(snp_path)
    seen: set = set()
    chroms: List[str] = []
    with open(snp_path, "r") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                c = parts[1]
                if c not in seen:
                    seen.add(c)
                    chroms.append(c)
    return chroms


def read_eigenstrat_geno(
    geno_path: str | Path,
    n_samples: int,
    n_snps: int,
) -> np.ndarray:
    """Read an EIGENSTRAT .geno file (text or packed) as counts of the variant allele.

    The file stores copies of the *reference* allele, column 5 of the .snp file (EIGENSOFT
    CONVERTF/README), so 2 means homozygous reference. This returns copies of the variant
    allele, column 6, like a VCF: 0 = hom_ref, 1 = het, 2 = hom_alt, -1 = missing.

    Returns array of shape (n_samples, n_snps).
    """
    geno_path = Path(geno_path)

    # Check for binary format by reading first 4 bytes
    with open(geno_path, "rb") as fh:
        magic = fh.read(4)

    if magic == b"TGEN":
        raise ValueError(f"{geno_path.name} is in transposed packed format (TGENO); convert it to EIGENSTRAT with convertf")
    if magic == b"GENO":
        return _read_binary_geno(geno_path, n_samples, n_snps)
    else:
        return _read_text_geno(geno_path, n_samples, n_snps)


def _read_text_geno(
    geno_path: Path, n_samples: int, n_snps: int
) -> np.ndarray:
    """Read text-format EIGENSTRAT .geno file."""
    result = np.full((n_samples, n_snps), -1, dtype=np.int8)
    with open(geno_path, "r") as fh:
        snp_idx = 0
        for line in fh:
            line = line.strip()
            if not line:
                continue
            if snp_idx >= n_snps:
                break
            for sample_idx in range(min(len(line), n_samples)):
                ch = line[sample_idx]
                if ch == "9":
                    result[sample_idx, snp_idx] = -1
                elif ch in ("0", "1", "2"):
                    result[sample_idx, snp_idx] = 2 - int(ch)
                else:
                    result[sample_idx, snp_idx] = -1
            snp_idx += 1
    if snp_idx != n_snps:
        raise ValueError(f"{geno_path.name} has {snp_idx} rows but the .snp file has {n_snps}")
    return result


def _read_binary_geno(
    geno_path: Path, n_samples: int, n_snps: int
) -> np.ndarray:
    """Read a PACKEDANCESTRYMAP .geno file, as written by EIGENSOFT (mcio.c, outpack; admutils.c, wbuff).

    Every record is max(48, ceil(n_samples / 4)) bytes. The first is the header
    "GENO <n_samples> <n_snps> <hashes>". In the rest each byte holds four genotypes, the
    first in the two highest bits: copies of the reference allele, 3 = missing.
    """
    record = max(48, ceil(n_samples / 4))
    raw = geno_path.read_bytes()
    header = raw[:record].split(b"\0")[0].split()
    if len(header) < 3 or (int(header[1]), int(header[2])) != (n_samples, n_snps):
        raise ValueError(f"{geno_path.name} header does not match {n_samples} samples and {n_snps} SNPs")
    if len(raw) != record * (n_snps + 1):
        raise ValueError(f"{geno_path.name} is truncated or not a packed .geno file")
    rows = np.frombuffer(raw, dtype=np.uint8)[record:].reshape(n_snps, record)
    codes = np.stack([(rows >> shift) & 3 for shift in (6, 4, 2, 0)], axis=2).reshape(n_snps, -1)[:, :n_samples]
    return np.where(codes == 3, -1, 2 - codes.astype(np.int8)).astype(np.int8).T


# ---------------------------------------------------------------------------
# Archaic genotype extraction
# ---------------------------------------------------------------------------


def archaic_sites(archaic_vcf: str | Path, chrom: Optional[str] = None) -> Dict[int, Tuple[str, str, int]]:
    """position -> (REF, ALT, ALT count) for the first sample of the archaic VCF (.vcf or .vcf.gz)."""
    sites: Dict[int, Tuple[str, str, int]] = {}
    with open_genetic_file(archaic_vcf) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            fields = line.strip().split("\t")
            if len(fields) < 10 or (chrom and normalise_chrom(fields[0]) != normalise_chrom(chrom)):
                continue
            fmt = fields[8].split(":")
            gt = fields[9].split(":")[fmt.index("GT")] if "GT" in fmt else "."
            sites[int(fields[1])] = (fields[3].upper(), fields[4].upper(), _parse_gt_string(gt))
    return sites


def extract_archaic_genotypes(
    archaic_vcf: str | Path,
    chrom: Optional[str] = None,
    positions: Optional[List[int]] = None,
) -> Dict[int, int]:
    """position -> ALT count (0, 1, 2, or -1 for missing), limited to `positions` when given."""
    wanted = None if positions is None else set(positions)
    return {
        pos: count for pos, (_, _, count) in archaic_sites(archaic_vcf, chrom).items()
        if wanted is None or pos in wanted
    }


def _parse_gt_string(gt_str: str) -> int:
    """Parse a VCF GT string to an integer genotype."""
    alleles = gt_str.replace("|", "/").split("/")
    if "." in alleles:
        return -1
    try:
        return min(sum(int(a) > 0 for a in alleles), 2)
    except ValueError:
        return -1


# ---------------------------------------------------------------------------
# Genotype table building
# ---------------------------------------------------------------------------


def build_genotype_table(
    ind_path: str | Path,
    snp_path: str | Path,
    geno_path: str | Path,
    archaic_vcf: str | Path,
    chrom: Optional[str] = None,
) -> Tuple[np.ndarray, List[int], List[str]]:
    """Build an IBDmix-format genotype table from EIGENSTRAT + archaic VCF.

    Returns:
        geno_table: array of shape (n_samples + 1, n_shared_snps)
                    Row 0 is archaic, rows 1..n are modern samples.
        positions: list of shared positions. Values count the .snp variant allele (column 6)
            in both, so sites whose alleles do not match are left out and swapped ones are flipped.
        sample_names: list of modern sample names
    """
    individuals = read_eigenstrat_ind(ind_path)
    n_samples = len(individuals)

    # Read all SNPs to get total count for geno reading
    all_snps = read_eigenstrat_snp(snp_path)
    n_total_snps = len(all_snps)

    modern_genos = read_eigenstrat_geno(geno_path, n_samples, n_total_snps)

    archaic = archaic_sites(archaic_vcf, chrom)
    columns: Dict[int, np.ndarray] = {}
    for i, snp in enumerate(all_snps):
        pos = int(snp["physical_pos"])
        if (chrom and snp["chrom"] != chrom) or pos not in archaic:
            continue
        (v_ref, v_alt, count), ref, alt = archaic[pos], snp["ref"].upper(), snp["alt"].upper()
        if v_ref == ref and v_alt in (alt, "."):
            a_count = count
        elif v_ref == alt and v_alt in (ref, "."):
            a_count = -1 if count < 0 else 2 - count
        else:
            continue
        columns[pos] = np.concatenate([[a_count], modern_genos[:, i]])
    shared_positions = sorted(columns)
    table = (np.stack([columns[p] for p in shared_positions], axis=1).astype(np.int8)
             if columns else np.empty((n_samples + 1, 0), dtype=np.int8))

    sample_names = [ind["name"] for ind in individuals]
    return table, shared_positions, sample_names


# ---------------------------------------------------------------------------
# IBDmix on genotype table
# ---------------------------------------------------------------------------


def run_ibdmix_on_table(
    geno_table: np.ndarray,
    positions: List[int],
    sample_names: List[str],
    chrom: str = "unknown",
    lod_threshold: float = PUBLISHED_LOD,
    archaic_name: str = "AltaiNeandertal",
) -> List[IntrogressionSegment]:
    """Score a pre-built genotype table: shape (n_samples + 1, n_snps), row 0 = archaic."""
    panel = ChromPanel(chrom, positions, geno_table[0], geno_table[1:])
    return score_panel(panel, sample_names, archaic_label(archaic_name), lod_threshold)


# ---------------------------------------------------------------------------
# Full chromosome pipeline
# ---------------------------------------------------------------------------


def run_chromosome(
    ind_path: str | Path,
    snp_path: str | Path,
    geno_path: str | Path,
    archaic_vcf: str | Path,
    chrom: str,
    lod_threshold: float = PUBLISHED_LOD,
    archaic_name: str = "AltaiNeandertal",
) -> List[IntrogressionSegment]:
    """Run the full introgression detection pipeline for one chromosome.

    Steps:
    1. Read EIGENSTRAT files
    2. Extract archaic genotypes
    3. Build genotype table
    4. Score with the IBDmix method
    5. Return segments
    """
    geno_table, positions, sample_names = build_genotype_table(
        ind_path, snp_path, geno_path, archaic_vcf, chrom=chrom
    )

    if len(positions) == 0:
        return []

    segments = run_ibdmix_on_table(
        geno_table, positions, sample_names,
        chrom=chrom, lod_threshold=lod_threshold,
        archaic_name=archaic_name,
    )

    return segments


# ---------------------------------------------------------------------------
# Parallel multi-chromosome pipeline
# ---------------------------------------------------------------------------


def _run_chrom_worker(args: tuple) -> List[dict]:
    """Worker function for parallel execution. Returns dicts (picklable)."""
    ind_path, snp_path, geno_path, archaic_vcf_pattern, chrom, lod, archaic_name = args

    # Resolve archaic VCF path for this chromosome
    archaic_vcf = Path(str(archaic_vcf_pattern).replace("{chrom}", chrom))
    if not archaic_vcf.exists():
        raise FileNotFoundError(f"no archaic VCF for chromosome {chrom}: {archaic_vcf.name}")

    segments = run_chromosome(
        ind_path, snp_path, geno_path, archaic_vcf,
        chrom=chrom, lod_threshold=lod,
        archaic_name=archaic_name,
    )
    return [s.to_dict() for s in segments]


def run_full_genome(
    ind_path: str | Path,
    snp_path: str | Path,
    geno_path: str | Path,
    archaic_vcf_pattern: str,
    output_dir: str | Path,
    archaic_name: str = "AltaiNeandertal",
    chroms: Optional[List[str]] = None,
    lod_threshold: float = PUBLISHED_LOD,
    n_workers: int = 4,
) -> List[IntrogressionSegment]:
    """Run introgression detection across all chromosomes in parallel.

    Args:
        archaic_vcf_pattern: Path with {chrom} placeholder, e.g.
            '/data/Altai/chr{chrom}_mq25_mapab100.vcf.gz'
        chroms: List of chromosome names to process. If None, auto-detect.
        n_workers: Number of parallel processes.

    Returns:
        List of all IntrogressionSegment across all chromosomes.
    """
    from concurrent.futures import ProcessPoolExecutor, as_completed

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if chroms is None:
        chroms = list_chromosomes(snp_path)
        # Filter to autosomes (1-22) for introgression analysis
        chroms = [c for c in chroms if c.isdigit() and 1 <= int(c) <= 22]

    print(f"Running {len(chroms)} chromosomes with {n_workers} workers")
    print(f"Archaic: {archaic_name}")
    print(f"VCF pattern: {archaic_vcf_pattern}")

    tasks = [
        (str(ind_path), str(snp_path), str(geno_path),
         archaic_vcf_pattern, chrom, lod_threshold,
         archaic_name)
        for chrom in chroms
    ]

    all_segment_dicts = []
    failed = []

    with ProcessPoolExecutor(max_workers=n_workers) as executor:
        futures = {
            executor.submit(_run_chrom_worker, task): task[4]
            for task in tasks
        }
        for future in as_completed(futures):
            chrom = futures[future]
            try:
                seg_dicts = future.result()
                all_segment_dicts.extend(seg_dicts)
                print(f"  chr{chrom}: {len(seg_dicts)} segments")
            except Exception as exc:
                failed.append(f"chr{chrom}: {exc}")
    if failed:
        # A total that silently leaves out chromosomes reads as less archaic ancestry.
        raise RuntimeError("no output written, because some chromosomes failed: " + "; ".join(sorted(failed)))

    # Convert dicts back to IntrogressionSegment objects
    segments = []
    for d in all_segment_dicts:
        segments.append(IntrogressionSegment(
            sample=d["sample"],
            chrom=d["chrom"],
            start=d["start"],
            end=d["end"],
            archaic_source=d["archaic_source"],
            method=d["method"],
            score=d["score"],
            num_variants=d["num_variants"],
        ))

    # Write combined BED output
    bed_path = output_dir / "all_segments.bed"
    with open(bed_path, "w") as f:
        for s in sorted(segments, key=lambda x: (x.chrom, x.start)):
            f.write(s.to_bed() + "\n")

    # Write summary CSV
    csv_path = output_dir / "segment_summary.csv"
    with open(csv_path, "w") as f:
        f.write("sample,chrom,start,end,length,archaic_source,method,score,num_variants\n")
        for s in segments:
            d = s.to_dict()
            f.write(f"{d['sample']},{d['chrom']},{d['start']},{d['end']},"
                    f"{d['length']},{d['archaic_source']},{d['method']},"
                    f"{d['score']},{d['num_variants']}\n")

    print(f"\nTotal: {len(segments)} segments across {len(chroms)} chromosomes")
    print(f"BED: {bed_path}")
    print(f"CSV: {csv_path}")

    return segments
