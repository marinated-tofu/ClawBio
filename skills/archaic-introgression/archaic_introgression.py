#!/usr/bin/env python3
"""Archaic introgression detection skill for ClawBio.

Finds stretches of Neanderthal or Denisovan DNA in a panel of modern genomes with the
IBDmix method (Chen et al. 2020, Cell 180:677-687): a log10 likelihood ratio per site,
from the archaic genotype, the modern genotype and the allele frequency in the panel,
summed into maximal-scoring segments.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.parsers import open_genetic_file  # noqa: E402
from clawbio.common.report import (  # noqa: E402
    generate_report_footer,
    generate_report_header,
    skill_version,
)
from clawbio.common.reproducibility import (  # noqa: E402
    write_checksums,
    write_commands_sh,
    write_environment_yml,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SPRIME_JAR = os.environ.get("SPRIME_JAR", "/opt/homebrew/bin/sprime.jar")

SKILL_DIR = Path(__file__).resolve().parent
DEMO_MODERN = SKILL_DIR / "examples" / "synthetic_modern.vcf"
DEMO_ARCHAIC = SKILL_DIR / "examples" / "synthetic_archaic.vcf"
VERSION = skill_version(__file__)

# Chen et al. 2020: STAR Methods and main text.
ARCHAIC_ERROR = 0.01  # allele error rate in the archaic genome
MODERN_ERROR_MAX = 0.002  # cap on the modern allele error rate
MODERN_ERROR_RATIO = 2.0  # modern error = ratio * minor allele frequency, up to the cap
PUBLISHED_LOD = 4.0
PUBLISHED_MIN_LENGTH = 50_000
MIN_PANEL = 10  # "we therefore recommend ... 10 individuals or more"
MIN_ALLELE_COUNT = 1  # IBDmix default: an allele seen this often or less is not informative

AUTOSOMES = {str(i) for i in range(1, 23)}
MAX_REF_MISMATCH = 0.10  # same-build files agree on REF almost everywhere

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class IntrogressionSegment:
    """A single detected archaic introgression segment."""

    sample: str
    chrom: str
    start: int
    end: int
    archaic_source: str = "Neanderthal"
    method: str = "ibdmix"
    score: float = 0.0
    num_variants: int = 0

    @property
    def length(self) -> int:
        """Length of the segment in base pairs."""
        return self.end - self.start

    def to_dict(self) -> dict:
        """Convert to dictionary including computed properties."""
        d = asdict(self)
        d["length"] = self.length
        return d

    def to_bed(self) -> str:
        """Return a BED-format line (0-based start)."""
        bed_start = self.start - 1 if self.start > 0 else 0
        return f"{self.chrom}\t{bed_start}\t{self.end}\t{self.sample}\t{self.score:.2f}"


# ---------------------------------------------------------------------------
# Tool discovery
# ---------------------------------------------------------------------------


def find_tool(name: str) -> Optional[str]:
    """Find an external tool binary on PATH.

    For sprime, also checks the default SPRIME_JAR location.
    Returns the path string or None.
    """
    name_lower = name.lower()

    if name_lower == "sprime":
        jar = Path(SPRIME_JAR)
        if jar.exists():
            return str(jar)
        # Also try PATH
        found = shutil.which("sprime")
        if found:
            return found
        return None

    # ibdmix, hmmix, or anything else
    found = shutil.which(name_lower)
    if found:
        return found

    # Try capitalised variants
    for variant in [name, name.upper(), name.capitalize()]:
        found = shutil.which(variant)
        if found:
            return found

    return None


def list_available_methods() -> List[str]:
    """Methods this skill can run. Sprime and hmmix are separate tools it does not call."""
    return ["ibdmix_fallback"]


# ---------------------------------------------------------------------------
# VCF parsing
# ---------------------------------------------------------------------------


def parse_vcf_samples(vcf_path: str | Path) -> List[str]:
    """Extract sample names from a VCF header line."""
    vcf_path = Path(vcf_path)
    with open_genetic_file(vcf_path) as fh:
        for line in fh:
            if line.startswith("#CHROM"):
                fields = line.strip().split("\t")
                return fields[9:]
    return []


def parse_vcf_variants(
    vcf_path: str | Path,
) -> List[Dict[str, str]]:
    """Parse variant records from a VCF file.

    Returns a list of dicts with keys: chrom, pos, id, ref, alt, info.
    """
    vcf_path = Path(vcf_path)
    variants: List[Dict[str, str]] = []
    with open_genetic_file(vcf_path) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            fields = line.strip().split("\t")
            if len(fields) < 8:
                continue
            info_str = fields[7]
            variants.append(
                {
                    "chrom": fields[0],
                    "pos": fields[1],
                    "id": fields[2],
                    "ref": fields[3],
                    "alt": fields[4],
                    "info": info_str,
                }
            )
    return variants


def parse_vcf_genotypes(vcf_path: str | Path) -> np.ndarray:
    """Parse genotypes from a VCF into a numpy array.

    Returns array of shape (n_samples, n_variants) with values:
      0 = hom_ref, 1 = het, 2 = hom_alt, -1 = missing
    """
    vcf_path = Path(vcf_path)
    samples = parse_vcf_samples(vcf_path)
    n_samples = len(samples)

    rows: List[List[int]] = []
    with open_genetic_file(vcf_path) as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            fields = line.strip().split("\t")
            if len(fields) < 10:
                continue
            # Find GT index in FORMAT
            fmt = fields[8].split(":")
            gt_idx = fmt.index("GT") if "GT" in fmt else 0

            geno_row: List[int] = []
            for i in range(9, 9 + n_samples):
                if i >= len(fields):
                    geno_row.append(-1)
                    continue
                gt_field = fields[i].split(":")[gt_idx]
                alleles = gt_field.replace("|", "/").split("/")
                if "." in alleles:
                    geno_row.append(-1)
                else:
                    alt_count = sum(int(a) > 0 for a in alleles)
                    geno_row.append(min(alt_count, 2))
            rows.append(geno_row)

    if not rows:
        return np.empty((n_samples, 0), dtype=np.int8)

    # Shape: (n_variants, n_samples) then transpose to (n_samples, n_variants)
    arr = np.array(rows, dtype=np.int8)
    return arr.T


def get_shared_positions(
    modern_vcf: str | Path, archaic_vcf: str | Path
) -> List[int]:
    """Return sorted positions present, on the same chromosome, in both VCFs."""
    modern, archaic = (
        {(normalise_chrom(v["chrom"]), int(v["pos"])) for v in parse_vcf_variants(path)}
        for path in (modern_vcf, archaic_vcf)
    )
    return sorted(pos for _, pos in modern & archaic)


def normalise_chrom(chrom: str) -> str:
    """`chr22` and `22` are the same chromosome."""
    return chrom[3:] if chrom.lower().startswith("chr") else chrom


def archaic_label(sample: str) -> str:
    """Name the archaic population from the reference sample's own name, or say it is not known."""
    lower = sample.lower()
    if "denis" in lower:
        return "Denisovan"
    if any(k in lower for k in ("neand", "vindija", "chagyr", "altai", "mezmaisk")):
        return "Neanderthal"
    return f"unspecified archaic ({sample})"


# ---------------------------------------------------------------------------
# Matching the two VCFs
# ---------------------------------------------------------------------------


@dataclass
class ChromPanel:
    """Matched genotypes for one chromosome. ALT allele counts, -1 for missing."""

    chrom: str
    positions: List[int]
    archaic: np.ndarray  # (n_sites,)
    modern: np.ndarray  # (n_samples, n_sites)


def _contig_lengths(vcf_path: str | Path) -> Dict[str, str]:
    lengths = {}
    with open_genetic_file(vcf_path) as fh:
        for line in fh:
            if not line.startswith("##"):
                break
            if line.startswith("##contig="):
                fields = dict(kv.split("=", 1) for kv in line[10:].strip().rstrip(">").split(",") if "=" in kv)
                if "ID" in fields and "length" in fields:
                    lengths[normalise_chrom(fields["ID"])] = fields["length"]
    return lengths


def _records(vcf_path: str | Path, columns: List[int]):
    """Yield (chrom, pos, ref, alt, [ALT counts]) for the given sample columns."""
    with open_genetic_file(vcf_path) as fh:
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue
            f = line.rstrip("\r\n").split("\t")
            if len(f) < 10 or "GT" not in f[8].split(":"):
                raise ValueError(f"{Path(vcf_path).name}: record without a GT field: {line[:60].strip()}")
            gt = f[8].split(":").index("GT")
            counts = []
            for c in columns:
                alleles = f[9 + c].split(":")[gt].replace("|", "/").split("/")
                counts.append(-1 if len(alleles) != 2 or "." in alleles else sum(a != "0" for a in alleles))
            yield normalise_chrom(f[0]), int(f[1]), f[3].upper(), f[4].upper(), counts


def load_panels(
    modern_vcf: str | Path, archaic_vcf: str | Path, archaic_sample: Optional[str] = None
) -> Tuple[List[str], str, List[ChromPanel], Dict[str, int]]:
    """Match modern and archaic genotypes site by site, as IBDmix's generate_gt does.

    A site is used when chromosome, position and REF agree and the archaic ALT is the modern
    ALT or absent. An archaic variant missing from the modern VCF counts as homozygous
    reference in every modern sample, because whole-genome VCFs list only variable sites.
    Raises ValueError when the files cannot be compared.
    """
    samples, archaics = parse_vcf_samples(modern_vcf), parse_vcf_samples(archaic_vcf)
    if not samples or not archaics:
        raise ValueError(f"no samples in {Path(archaic_vcf if samples else modern_vcf).name}")
    if archaic_sample and archaic_sample not in archaics:
        raise ValueError(f"archaic sample {archaic_sample} not found; the file has {', '.join(archaics)}")
    if not archaic_sample and len(archaics) > 1:
        raise ValueError(f"{Path(archaic_vcf).name} has several samples; choose one: {', '.join(archaics)}")
    archaic_sample = archaic_sample or archaics[0]

    a_len, m_len = _contig_lengths(archaic_vcf), _contig_lengths(modern_vcf)
    for chrom in sorted(set(a_len) & set(m_len)):
        if a_len[chrom] != m_len[chrom]:
            raise ValueError(
                f"the files are on different genome builds: chromosome {chrom} is {m_len[chrom]} bp in the modern "
                f"file and {a_len[chrom]} bp in the archaic file. Lift one over first."
            )

    qc = dict.fromkeys(
        ("shared_sites", "archaic_only_sites", "modern_only_sites", "ref_mismatch", "alt_mismatch",
         "not_biallelic_snv", "not_autosomal"), 0)
    archaic: Dict[str, Dict[int, tuple]] = {}
    for chrom, pos, ref, alt, (count,) in _records(archaic_vcf, [archaics.index(archaic_sample)]):
        archaic.setdefault(chrom, {})[pos] = (ref, alt, count)

    columns = list(range(len(samples)))
    rows: Dict[str, Dict[int, tuple]] = {}
    compared = 0
    for chrom, pos, ref, alt, counts in _records(modern_vcf, columns):
        if chrom not in AUTOSOMES:
            qc["not_autosomal"] += 1
            continue
        site = archaic.get(chrom, {}).get(pos)
        used = rows.setdefault(chrom, {})
        if len(ref) != 1 or alt not in ("A", "C", "G", "T"):
            qc["not_biallelic_snv"] += 1
            used[pos] = ()  # seen, so the archaic record here is not "absent from the modern file"
        elif site is None:
            qc["modern_only_sites"] += 1
        else:
            compared += 1
            if site[0] != ref:
                qc["ref_mismatch"] += 1
                used[pos] = ()
            elif site[1] not in (".", alt):
                qc["alt_mismatch"] += 1
                used[pos] = ()
            else:
                qc["shared_sites"] += 1
                used[pos] = (site[2], counts)
    if not qc["shared_sites"] and not qc["ref_mismatch"]:
        raise ValueError(
            "the two files share no autosomal SNV position. Check that they cover the same chromosomes and "
            "use the same genome build (published archaic genomes are usually on GRCh37/hg19)."
        )
    if qc["ref_mismatch"] > MAX_REF_MISMATCH * compared:
        raise ValueError(
            f"REF differs at {qc['ref_mismatch']} of {compared} shared positions, so the files are not on the "
            "same genome build. Lift one over first."
        )

    panels = []
    for chrom in sorted(rows, key=int):
        used = rows[chrom]
        last = max(used, default=0)
        for pos, (_, alt, count) in archaic.get(chrom, {}).items():
            if pos not in used and pos < last and count > 0 and len(alt) == 1:
                used[pos] = (count, [0] * len(samples))
                qc["archaic_only_sites"] += 1
        positions = sorted(p for p, v in used.items() if v)
        if positions:
            panels.append(ChromPanel(
                chrom, positions,
                np.array([used[p][0] for p in positions], dtype=np.int8),
                np.array([used[p][1] for p in positions], dtype=np.int8).T,
            ))
    return samples, archaic_sample, panels, qc


# ---------------------------------------------------------------------------
# IBDmix scoring
# ---------------------------------------------------------------------------


def site_lods(archaic: np.ndarray, modern: np.ndarray) -> np.ndarray:
    """LOD that each modern sample shares a haplotype with the archaic genome, per site.

    Chen et al. 2020, equation for the IBD likelihood ratio: the numerator lets the two
    genomes share one allele up to genotyping error, the denominator draws alleles from the
    panel frequency. Missing genotypes score 0. Where one allele is seen MIN_ALLELE_COUNT
    times or less, only opposite homozygotes count (they are evidence against sharing).
    """
    called = modern >= 0
    n = 2 * called.sum(axis=0)
    alt = np.where(called, modern, 0).sum(axis=0)
    p_alt = np.divide(alt, n, out=np.zeros(len(archaic)), where=n > 0)
    p_ref = 1 - p_alt
    informative = (alt > MIN_ALLELE_COUNT) & (n - alt > MIN_ALLELE_COUNT)

    e_mod = np.minimum(MODERN_ERROR_RATIO * np.minimum(p_alt, p_ref), MODERN_ERROR_MAX)
    same = (1 - ARCHAIC_ERROR) * (1 - e_mod) + ARCHAIC_ERROR * e_mod
    diff = (1 - ARCHAIC_ERROR) * e_mod + ARCHAIC_ERROR * (1 - e_mod)
    norm = 1 - ARCHAIC_ERROR * (1 - ARCHAIC_ERROR)

    lods = np.zeros(modern.shape)
    with np.errstate(divide="ignore", invalid="ignore"):
        for allele, p_same, p_other in ((0, p_ref, p_alt), (2, p_alt, p_ref)):
            at = archaic == allele
            table = {
                allele: np.log10(same / p_same / norm),
                1: np.log10((same / p_same + diff / p_other) / (2 * norm)),
                2 - allele: np.log10(diff / p_other / norm),
            }
            for genotype, value in table.items():
                usable = at & (informative | (genotype == 2 - allele))
                lods += np.where((modern == genotype) & usable, value, 0.0)
        het = (archaic == 1) & informative
        scale = 3 - 2 * norm
        for genotype, p in ((0, p_ref), (1, 2 * p_ref * p_alt), (2, p_alt)):
            lods += np.where((modern == genotype) & het, -np.log10(p * scale), 0.0)
    return lods


def call_segments(lods, positions: List[int], threshold: float) -> List[Tuple[int, int, float, int]]:
    """Maximal-scoring runs as (start, end, LOD, sites with positive LOD), both ends included.

    A run grows until its running total falls below zero, is cut back to where the total
    peaked, and the sites after the peak are scanned again.
    """
    lods = [float(x) for x in lods]
    found, i, n = [], 0, len(lods)
    while i < n:
        if lods[i] < 0:
            i += 1
            continue
        total = best = lods[i]
        peak, j = i, i + 1
        while j < n:
            total += lods[j]
            if total >= best:
                best, peak = total, j
            elif total < 0:
                break
            j += 1
        if best >= threshold:
            found.append((positions[i], positions[peak], best, sum(x > 0 for x in lods[i:peak + 1])))
        i = peak + 1
    return found


def score_panel(
    panel: ChromPanel, samples: List[str], source: str, lod_threshold: float,
    min_length: int = 0, only: Optional[List[str]] = None,
) -> List[IntrogressionSegment]:
    """Segments for one chromosome. Frequencies always come from the whole panel."""
    lods = site_lods(panel.archaic, panel.modern)
    return [
        IntrogressionSegment(
            sample=name, chrom=panel.chrom, start=start, end=end, archaic_source=source,
            method="ibdmix", score=round(score, 4), num_variants=n,
        )
        for row, name in enumerate(samples) if only is None or name in only
        for start, end, score, n in call_segments(lods[row], panel.positions, lod_threshold)
        if end - start >= min_length
    ]


def run_ibdmix(
    modern_vcf: str | Path,
    archaic_vcf: str | Path,
    output_dir: str | Path | None = None,
    lod_threshold: float = PUBLISHED_LOD,
    samples: Optional[List[str]] = None,
    min_length: int = 0,
    archaic_sample: Optional[str] = None,
) -> List[IntrogressionSegment]:
    """Segments of archaic ancestry in every sample (or those in `samples`)."""
    names, archaic_name, panels, _ = load_panels(modern_vcf, archaic_vcf, archaic_sample)
    return [
        seg for panel in panels
        for seg in score_panel(panel, names, archaic_label(archaic_name), lod_threshold, min_length, samples)
    ]


# ---------------------------------------------------------------------------
# Summary and reporting
# ---------------------------------------------------------------------------


def compute_summary(
    segments: List[IntrogressionSegment], samples: Optional[List[str]] = None
) -> Dict[str, dict]:
    """Per-individual totals. Every name in `samples` appears, also with no segment."""
    by_sample: Dict[str, List[IntrogressionSegment]] = {name: [] for name in samples or []}
    for seg in segments:
        by_sample.setdefault(seg.sample, []).append(seg)

    summary: Dict[str, dict] = {}
    for sample, segs in by_sample.items():
        lengths = [s.length for s in segs]
        scores = [s.score for s in segs]
        summary[sample] = {
            "total_segments": len(segs),
            "total_length_bp": sum(lengths),
            "mean_segment_length": round(sum(lengths) / len(segs), 1) if segs else 0.0,
            "mean_score": round(sum(scores) / len(scores), 4) if scores else 0.0,
        }
    return summary


def write_bed(segments: List[IntrogressionSegment], output_dir: Path) -> Path:
    """Write a BED file of introgression segments."""
    bed_path = output_dir / "segments.bed"
    with open(bed_path, "w", encoding="utf-8") as fh:
        fh.write("#chrom\tstart\tend\tsample\tscore\n")
        for seg in segments:
            fh.write(seg.to_bed() + "\n")
    return bed_path


def write_report(result: dict, inputs: List[Path], output_dir: Path) -> Path:
    """Write report.md for a reader who has not seen the JSON."""
    sites = result["sites"]
    lines = [
        generate_report_header(
            title="Archaic Introgression Report", skill_name="archaic-introgression", skill_version=VERSION,
            input_files=inputs,
            extra_metadata={
                "Archaic reference": f"{result['archaic_sample']} ({result['archaic_source']})",
                "Panel": f"{result['panel_size']} modern samples, {result['num_samples']} reported",
                "Chromosomes": ", ".join(result["chromosomes"]),
                "Cutoffs": f"LOD >= {result['lod_threshold']:g}, length >= {result['min_length_bp']:,} bp",
            },
        ),
        "## Segments per person\n",
        "| Sample | Segments | Total length (kb) | Mean LOD |\n|---|---:|---:|---:|",
        *(f"| {name} | {s['total_segments']} | {s['total_length_bp'] / 1000:.1f} | {s['mean_score']:.2f} |"
          for name, s in result["summary"].items()),
        "\n## Segments\n",
    ]
    if result["segments"]:
        lines += [
            "| Sample | Chromosome | Start | End | Length (kb) | LOD | Supporting sites |\n|---|---|---:|---:|---:|---:|---:|",
            *(f"| {s['sample']} | {s['chrom']} | {s['start']} | {s['end']} | {s['length'] / 1000:.1f} | "
              f"{s['score']:.2f} | {s['num_variants']} |" for s in result["segments"]),
        ]
    else:
        lines.append("None passed the cutoffs. This is not evidence that these people have no archaic ancestry.")
    lines.append(f"""
## Sites

{sites['shared_sites']} sites matched on chromosome, position, REF and ALT. {sites['archaic_only_sites']} archaic variants were
absent from the modern file and were counted as homozygous reference in everyone, which is right for whole-genome
data and wrong for array or exome data. Left out: {sites['ref_mismatch']} with a different REF, {sites['alt_mismatch']} with a different
ALT, {sites['not_biallelic_snv']} that are not biallelic SNVs and {sites['not_autosomal']} not on chromosomes 1 to 22.

## How to read this

- A segment is a stretch where the person's genotypes fit sharing a haplotype with {result['archaic_sample']} better than
  they fit the allele frequencies in this panel. LOD 4 means 10,000 to 1 under that model.
- Totals cover only the chromosomes and sites in these files. They are **not** a percentage of the genome.
- Neanderthals and Denisovans share ancestry, so one archaic genome alone cannot tell which of them a segment came from.
- No CpG, segmental duplication or accessibility mask was applied, unlike the published analysis.
- A segment says nothing about health or traits.

## Method

IBDmix (Chen et al. 2020, Cell 180:677-687), Python implementation. Archaic error {ARCHAIC_ERROR}, modern error up to
{MODERN_ERROR_MAX}, allele frequencies from this panel. The published analysis used LOD >= 4 and length >= 50 kb.
""")
    path = output_dir / "report.md"
    path.write_text("\n".join(lines) + generate_report_footer(), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Detect archaic introgression segments in modern human genomes",
    )
    parser.add_argument(
        "--input", "-i",
        type=str,
        help="Path to modern human VCF file",
    )
    parser.add_argument(
        "--archaic", "-a",
        type=str,
        help="Path to archaic reference VCF file",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="/tmp/introgression_output",
        help="Output directory (default: /tmp/introgression_output)",
    )
    parser.add_argument(
        "--method", "-m",
        type=str,
        default="ibdmix",
        choices=["ibdmix", "sprime", "hmmix"],
        help="Detection method. Only ibdmix can run here; sprime and hmmix stop with an explanation",
    )
    parser.add_argument(
        "--samples", "-s",
        type=str,
        default=None,
        help="Comma-separated list of sample names to analyse",
    )
    parser.add_argument(
        "--lod",
        type=float,
        default=PUBLISHED_LOD,
        help="Minimum LOD of a segment (default: 4.0, as published)",
    )
    parser.add_argument(
        "--min-length",
        type=int,
        default=PUBLISHED_MIN_LENGTH,
        help="Minimum segment length in bp (default: 50000, as published)",
    )
    parser.add_argument(
        "--archaic-sample",
        default=None,
        help="Which sample to use when the archaic VCF has several",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run with bundled demo data",
    )
    return parser


def write_reproducibility(
    output_dir: Path, opts: argparse.Namespace, outputs: List[Path]
) -> None:
    """Write reproducibility/ (commands.sh, environment.yml, checksums.sha256)."""
    cmd = ["python", "skills/archaic-introgression/archaic_introgression.py"]
    if opts.demo:
        cmd.append("--demo")
    else:
        cmd += ["--input", opts.input, "--archaic", opts.archaic]
    cmd += ["--output", str(output_dir), "--method", opts.method, "--lod", str(opts.lod),
            "--min-length", str(opts.min_length)]
    if opts.archaic_sample:
        cmd += ["--archaic-sample", opts.archaic_sample]
    if opts.samples:
        cmd += ["--samples", opts.samples]
    write_commands_sh(output_dir, shlex.join(cmd))
    env_path = write_environment_yml(
        output_dir, "clawbio-archaic-introgression", [], conda_deps=["numpy"]
    )
    write_checksums([*outputs, env_path], output_dir, anchor=output_dir)


def main(args: Optional[List[str]] = None) -> int:
    """Main entry point."""
    parser = build_parser()
    opts = parser.parse_args(args)

    if opts.method != "ibdmix":
        needs = {
            "sprime": "Sprime takes a modern outgroup panel and a genetic map instead of an archaic genome "
                      "(https://github.com/browning-lab/sprime)",
            "hmmix": "hmmix takes an outgroup panel, an ancestral genome and callability masks instead of an archaic "
                     "genome (https://github.com/LauritsSkov/Introgression-detection)",
        }[opts.method]
        print(f"Error: this skill does not run {opts.method}. {needs}. Run it directly, or use --method ibdmix.",
              file=sys.stderr)
        return 1

    if opts.demo:
        opts.input = str(DEMO_MODERN)
        opts.archaic = str(DEMO_ARCHAIC)

    if not opts.input or not opts.archaic:
        parser.error("--input and --archaic are required (or use --demo)")
    if not (opts.lod > 0 and opts.min_length >= 0):
        parser.error("--lod must be above 0 and --min-length at least 0")

    for label, name in (("modern", opts.input), ("archaic", opts.archaic)):
        if not Path(name).is_file():
            print(f"Error: {label} VCF not found: {name}", file=sys.stderr)
            return 1

    try:
        names, archaic_name, panels, sites = load_panels(opts.input, opts.archaic, opts.archaic_sample)
        chosen = [s.strip() for s in opts.samples.split(",")] if opts.samples else names
        unknown = [s for s in chosen if s not in names]
        if unknown:
            raise ValueError(f"not in the modern VCF: {', '.join(unknown)}")
        if len(names) < MIN_PANEL:
            raise ValueError(
                f"the modern VCF has {len(names)} sample(s) and IBDmix needs at least {MIN_PANEL}, because it scores "
                "sharing against allele frequencies in the panel. Merge with people from a similar population, for "
                "example 1000 Genomes, then name the person with --samples."
            )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    source = archaic_label(archaic_name)
    every = [s for p in panels for s in score_panel(p, names, source, opts.lod, 0, chosen)]
    segments = [s for s in every if s.length >= opts.min_length]
    summary = compute_summary(segments, chosen)
    result = {
        "method": "ibdmix",
        "implementation": "clawbio-python",
        "lod_threshold": opts.lod,
        "min_length_bp": opts.min_length,
        "archaic_sample": archaic_name,
        "archaic_source": source,
        "panel_size": len(names),
        "num_samples": len(chosen),
        "chromosomes": [p.chrom for p in panels],
        "sites": sites,
        "segments_below_min_length": len(every) - len(segments),
        "segments": [s.to_dict() for s in segments],
        "summary": summary,
    }

    output_dir = Path(opts.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "introgression_results.json"
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    bed_path = write_bed(segments, output_dir)
    report_path = write_report(result, [Path(opts.input), Path(opts.archaic)], output_dir)
    write_reproducibility(output_dir, opts, [report_path, json_path, bed_path])

    print(f"{sites['shared_sites']} shared sites; archaic reference {archaic_name} ({source})")
    print(f"Found {len(segments)} introgression segment(s) with LOD >= {opts.lod:g} and length >= {opts.min_length:,} bp "
          f"({len(every) - len(segments)} shorter ones left out)")
    for sample, stats in summary.items():
        if stats["total_segments"]:
            print(f"  {sample}: {stats['total_segments']} segments, {stats['total_length_bp']} bp total, "
                  f"mean LOD {stats['mean_score']}")
    print(f"\nReport: {report_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
