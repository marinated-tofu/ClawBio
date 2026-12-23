#!/usr/bin/env python3
"""Ancestry PCA: population structure within one multi-sample VCF.

Usage:
    python ancestry_pca.py --input cohort.vcf --pop-map pops.csv --output results/
    python ancestry_pca.py --demo --output results/
    python ancestry_pca.py --demo          # text summary to stdout

No reference panel is bundled or downloaded: the axes describe only the samples in the VCF.

Computes PCA on VCF genotype data, coloured by population labels, and
produces a multi-panel figure (PC1v2, PC2v3, PC1v3, scree plot) plus a
markdown report with tables and reproducibility metadata.
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Shared library imports
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.parsers import open_genetic_file, parse_vcf_matrix
from clawbio.common.checksums import sha256_file as _sha256_file
from clawbio.common.report import (
    generate_report_header,
    generate_report_footer,
    skill_version,
    write_result_json,
)
from clawbio.common.reproducibility import (
    write_checksums,
    write_commands_sh,
    write_environment_yml,
)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SKILL_DIR = Path(__file__).resolve().parent
VERSION = skill_version(__file__)
DEMO_VCF = _PROJECT_ROOT / "examples" / "demo_populations.vcf"
DEMO_POP_MAP = _PROJECT_ROOT / "examples" / "demo_population_map.csv"

MIN_SAMPLES = 3  # two samples always lie on one line, whatever their ancestry
MAX_SAMPLE_MISSING = 0.10  # PLINK's --mind default
NON_AUTOSOMAL = {"X", "Y", "XY", "M", "MT"}

# Colourblind-friendly palette (Wong 2011 + extras)
POP_COLOURS = {
    "AFR": "#E69F00",
    "AMR": "#56B4E9",
    "EAS": "#009E73",
    "EUR": "#F0E442",
    "SAS": "#0072B2",
    "OCE": "#D55E00",
    "MID": "#CC79A7",
}
_FALLBACK_COLOURS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
]


def _get_colour(pop: str, idx: int = 0) -> str:
    """Return a colour for a population label."""
    upper = pop.upper()
    if upper in POP_COLOURS:
        return POP_COLOURS[upper]
    return _FALLBACK_COLOURS[idx % len(_FALLBACK_COLOURS)]


# ===================================================================
# Population map
# ===================================================================


def load_population_map(
    filepath: Optional[Path], samples: List[str]
) -> Dict[str, str]:
    """Parse a CSV/TSV population map or infer from sample ID prefixes.

    Accepts files with columns like sample_id/population (flexible naming).
    """
    if filepath and Path(filepath).exists():
        filepath = Path(filepath)
        with open(filepath, encoding="utf-8-sig") as handle:
            sep = "\t" if "\t" in handle.readline() else ","
        # IDs such as 001 and labels such as NA must stay text.
        df = pd.read_csv(filepath, sep=sep, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        col_map = {}
        pop_found = sid_found = False
        for col in df.columns:
            lower = col.lower().strip()
            if not pop_found and lower in (
                "population", "ancestry", "pop", "superpopulation",
            ):
                col_map[col] = "population"
                pop_found = True
            elif not sid_found and lower in (
                "sample_id", "sample", "id", "iid",
            ):
                col_map[col] = "sample_id"
                sid_found = True
        df = df.rename(columns=col_map)
        if "population" not in df.columns:
            raise ValueError(
                "No population column found. Columns: %s" % list(df.columns)
            )
        if "sample_id" not in df.columns:
            raise ValueError(
                "No sample_id column found. Columns: %s" % list(df.columns)
            )
        return dict(zip(df["sample_id"].astype(str), df["population"].astype(str)))

    # Infer from sample ID prefix (e.g. AFR_001 -> AFR)
    pop_map = {}
    for s in samples:
        prefix = s.split("_")[0].upper()
        pop_map[s] = prefix if prefix else "UNKNOWN"
    return pop_map


def assign_populations(pop_map_path: Optional[Path], samples: List[str]) -> Tuple[List[str], dict]:
    """Label every sample and record where the labels came from."""
    if pop_map_path and not Path(pop_map_path).is_file():
        raise ValueError("population map not found: %s" % pop_map_path)
    pop_map = load_population_map(pop_map_path, samples)
    unmapped = [s for s in samples if s not in pop_map]
    if len(unmapped) == len(samples):
        raise ValueError(
            "none of the %d VCF samples is in %s (VCF IDs start with %s)"
            % (len(samples), Path(pop_map_path).name, ", ".join(samples[:3]))
        )
    return [pop_map.get(s, "UNKNOWN") for s in samples], {
        "label_source": "population_map" if pop_map_path else "sample_id_prefix",
        "samples_not_in_map": unmapped,
    }


# ===================================================================
# Genotypes
# ===================================================================


def load_genotypes(vcf_path: Path) -> Tuple[List[str], np.ndarray, dict]:
    """Read the VCF and keep the autosomal biallelic SNVs that vary between samples.

    Returns samples, the (n_samples, n_kept) matrix and what was left out.
    """
    try:
        samples, _, matrix = parse_vcf_matrix(vcf_path)
    except IndexError:
        raise ValueError("%s is not a tab-separated VCF with genotype columns" % vcf_path.name) from None
    if len(samples) < MIN_SAMPLES:
        raise ValueError(
            "PCA compares samples with each other and needs at least %d; %s has %d sample(s). "
            "Merge the sample with a reference panel first." % (MIN_SAMPLES, vcf_path.name, len(samples))
        )
    excluded = dict.fromkeys(
        ("multi_allelic", "not_a_snv", "not_autosomal", "duplicate_position", "no_variation"), 0)
    keep, seen, row = [], set(), -1
    with open_genetic_file(vcf_path) as handle:
        for line in handle:
            if line.startswith("#"):
                continue
            row += 1
            chrom, pos, _, ref, alt = line.rstrip("\n").split("\t", 5)[:5]
            chrom = chrom[3:] if chrom.lower().startswith("chr") else chrom
            called = matrix[:, row][matrix[:, row] >= 0]
            if "," in alt:
                excluded["multi_allelic"] += 1
            elif len(ref) != 1 or alt.upper() not in ("A", "C", "G", "T"):
                excluded["not_a_snv"] += 1
            elif chrom.upper() in NON_AUTOSOMAL:
                excluded["not_autosomal"] += 1
            elif (chrom, pos) in seen:
                excluded["duplicate_position"] += 1
            elif called.size == 0 or called.min() == called.max():
                excluded["no_variation"] += 1
            else:
                seen.add((chrom, pos))
                keep.append(row)
    if not keep:
        raise ValueError(
            "no autosomal biallelic SNV varies between the samples of %s, so there is no PCA to report "
            "(%s)" % (vcf_path.name, ", ".join("%s: %d" % kv for kv in excluded.items() if kv[1]))
        )
    matrix = matrix[:, keep]
    missing = (matrix < 0).mean(axis=1)
    return samples, matrix, {
        "variants_input": row + 1,
        "variants_excluded": excluded,
        "high_missingness_samples": {
            s: round(float(m), 4) for s, m in zip(samples, missing) if m > MAX_SAMPLE_MISSING
        },
    }


def qc_warnings(qc: dict) -> List[str]:
    """Sentences the reader needs before trusting the plot."""
    notes = []
    if qc["high_missingness_samples"]:
        notes.append(
            "Over %d%% of genotypes are missing for %s. Missing calls are filled with the site mean, which "
            "pulls a sample towards the centre and can look like admixture. Do not interpret where they sit."
            % (MAX_SAMPLE_MISSING * 100,
               ", ".join("%s (%.1f%%)" % (s, m * 100) for s, m in qc["high_missingness_samples"].items()))
        )
    if qc["label_source"] == "sample_id_prefix":
        notes.append(
            "No population map was given, so labels were guessed from the text before the first `_` in each "
            "sample ID. They are not ancestry calls."
        )
    if qc["samples_not_in_map"]:
        notes.append("Not in the population map, labelled UNKNOWN: %s." % ", ".join(qc["samples_not_in_map"]))
    return notes


# ===================================================================
# PCA computation
# ===================================================================


def compute_pca(
    geno_matrix: np.ndarray, n_components: int = 10
) -> Tuple[np.ndarray, np.ndarray]:
    """Run PCA on a genotype matrix (0/1/2/-1 encoding).

    Missing values (-1) are mean-imputed per variant.

    Returns:
        coords: (n_samples, n_components) PC coordinates
        explained_var: explained variance ratio per component
    """
    from sklearn.decomposition import PCA

    mat = geno_matrix.astype(np.float64).copy()

    # Mean-impute missing values per variant
    for j in range(mat.shape[1]):
        col = mat[:, j]
        missing = col == -1
        if missing.any():
            valid_mean = col[~missing].mean() if (~missing).any() else 0.0
            col[missing] = valid_mean

    n_components = min(n_components, mat.shape[0] - 1, mat.shape[1])
    n_components = max(1, n_components)
    pca = PCA(n_components=n_components)
    coords = pca.fit_transform(mat)
    return coords, pca.explained_variance_ratio_


# ===================================================================
# Visualisation
# ===================================================================


def plot_pca_composite(
    coords: np.ndarray,
    explained_var: np.ndarray,
    sample_pops: List[str],
    output_path: Path,
) -> None:
    """4-panel PCA composite figure.

    Panel A: PC1 vs PC2 (main structure)
    Panel B: PC2 vs PC3 (finer structure)
    Panel C: PC1 vs PC3 (third axis)
    Panel D: Scree plot (variance explained)
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pops_unique = sorted(set(sample_pops))
    colour_map = {
        pop: _get_colour(pop, i) for i, pop in enumerate(pops_unique)
    }

    n_pcs = coords.shape[1]

    fig, axes = plt.subplots(2, 2, figsize=(14, 12))
    fig.suptitle("Ancestry Decomposition PCA", fontsize=16, fontweight="bold")

    # Helper for scatter panels
    def _scatter(ax, pc_x, pc_y, title):
        if pc_x >= n_pcs or pc_y >= n_pcs:
            ax.set_visible(False)
            return
        for pop in pops_unique:
            mask = [p == pop for p in sample_pops]
            ax.scatter(
                coords[mask, pc_x], coords[mask, pc_y],
                c=colour_map[pop], label=pop,
                s=50, alpha=0.8, edgecolors="white", linewidths=0.3,
            )
        var_x = explained_var[pc_x] * 100 if pc_x < len(explained_var) else 0
        var_y = explained_var[pc_y] * 100 if pc_y < len(explained_var) else 0
        ax.set_xlabel("PC%d (%.1f%%)" % (pc_x + 1, var_x))
        ax.set_ylabel("PC%d (%.1f%%)" % (pc_y + 1, var_y))
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        ax.legend(title="Population", fontsize=7, loc="best", framealpha=0.9)

    # Panel A: PC1 vs PC2
    _scatter(axes[0, 0], 0, 1, "A. PC1 vs PC2")

    # Panel B: PC2 vs PC3
    _scatter(axes[0, 1], 1, 2, "B. PC2 vs PC3")

    # Panel C: PC1 vs PC3
    _scatter(axes[1, 0], 0, 2, "C. PC1 vs PC3")

    # Panel D: Scree plot
    ax_scree = axes[1, 1]
    n_show = min(len(explained_var), 10)
    pcs = range(1, n_show + 1)
    var_pcts = [v * 100 for v in explained_var[:n_show]]
    cum_var = np.cumsum(var_pcts)

    ax_scree.bar(pcs, var_pcts, color="#2196F3", alpha=0.8, label="Individual")
    ax_scree.plot(pcs, cum_var, "o-", color="#F44336", label="Cumulative")
    ax_scree.set_xlabel("Principal Component")
    ax_scree.set_ylabel("Variance Explained (%)")
    ax_scree.set_title("D. Scree Plot")
    ax_scree.set_xticks(list(pcs))
    ax_scree.legend(loc="center right")
    ax_scree.grid(True, axis="y", alpha=0.3)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(output_path, dpi=200)
    plt.close(fig)


# ===================================================================
# Report generation
# ===================================================================


def generate_report(
    input_path: Path,
    pop_map_path: Optional[Path],
    n_samples: int,
    n_variants: int,
    n_components: int,
    explained_var: np.ndarray,
    pop_counts: Dict[str, int],
    output_dir: Path,
    figures_generated: bool,
    qc: Optional[dict] = None,
) -> str:
    """Generate the ancestry PCA markdown report."""
    header = generate_report_header(
        title="Ancestry Decomposition PCA",
        skill_name="claw-ancestry-pca",
        skill_version=VERSION,
        input_files=[input_path] + ([pop_map_path] if pop_map_path else []),
        extra_metadata={
            "Samples": str(n_samples),
            "Populations": str(len(pop_counts)),
            "Variants analysed": str(n_variants),
            "Components computed": str(n_components),
        },
    )

    # Variance table
    n_show = min(len(explained_var), 10)
    var_rows = []
    cum = 0.0
    for i in range(n_show):
        pct = explained_var[i] * 100
        cum += pct
        var_rows.append("| PC%d | %.2f%% | %.2f%% |" % (i + 1, pct, cum))
    var_table = "\n".join(var_rows)

    # Population table
    total = sum(pop_counts.values())
    pop_rows = []
    for pop in sorted(pop_counts.keys()):
        count = pop_counts[pop]
        pct = count / total * 100 if total > 0 else 0
        pop_rows.append("| %s | %d | %.1f%% |" % (pop, count, pct))
    pop_table = "\n".join(pop_rows)

    # Figure reference
    fig_section = ""
    if figures_generated:
        fig_section = """## PCA Plots

![PCA Composite](figures/pca_composite.png)

**Panel A** (PC1 vs PC2): Main axis of population structure.
**Panel B** (PC2 vs PC3): Finer population differentiation.
**Panel C** (PC1 vs PC3): Third axis of variation.
**Panel D** (Scree plot): Variance explained per component.
"""

    notes, site_line = "", ""
    if qc:
        warnings = qc_warnings(qc)
        if warnings:
            notes = "## Warnings\n\n" + "\n".join("- " + w for w in warnings) + "\n\n"
        dropped = ", ".join("%s %d" % (k.replace("_", " "), v) for k, v in qc["variants_excluded"].items() if v)
        site_line = "- **Sites**: %d of %d VCF records used%s\n" % (
            n_variants, qc["variants_input"], " (left out: %s)" % dropped if dropped else "")
    # Without structure the variance is spread evenly over the available axes.
    flat = 100.0 / max(1, min(n_samples - 1, n_variants))

    body = """%(notes)s## Variance Explained

| Component | Variance | Cumulative |
|-----------|----------|------------|
%(var_table)s

## Population Composition

| Population | Count | Proportion |
|------------|-------|------------|
%(pop_table)s

%(fig_section)s
## Interpretation

- **No reference panel was used.** Axes describe only the samples in this VCF. A sample's position is not a
  placement among world populations and not a percentage of any ancestry.
- With no structure at all, each PC would explain about %(flat).2f%%. PCs close to that are mostly noise.
- Close relatives, genotyping batches and long LD blocks can also create a PC. This skill does not test for them.
- The sign of a PC is arbitrary: left and right can swap between runs or tools.

## Methods

- **Tool**: ClawBio Ancestry PCA v%(version)s
- **PCA**: scikit-learn PCA on the centred, unscaled 0/1/2 count of ALT alleles
- **Missing data**: Per-variant mean imputation
%(site_line)s- **Not done**: LD pruning, removal of relatives, minor allele frequency filter, comparison with a reference panel

## References

- To compare with world populations, merge the cohort with a panel before running, for example
  Mallick, S. et al. (2016). The Simons Genome Diversity Project. Nature, 538, 201-206.
- Corpas, M. (2026). ClawBio. https://github.com/ClawBio/ClawBio

## Reproducibility

```bash
python skills/claw-ancestry-pca/ancestry_pca.py \\
    --input %(input_name)s %(pop_map_flag)s--output %(output_name)s
```
""" % {
        "notes": notes,
        "flat": flat,
        "version": VERSION,
        "site_line": site_line,
        "var_table": var_table,
        "pop_table": pop_table,
        "fig_section": fig_section,
        "input_name": input_path.name,
        "pop_map_flag": ("--pop-map %s " % pop_map_path.name) if pop_map_path else "",
        "output_name": output_dir.name,
    }

    footer = generate_report_footer()
    return header + body + footer


# ===================================================================
# Main pipeline
# ===================================================================


def run_analysis(
    input_path: Path,
    pop_map_path: Optional[Path],
    output_dir: Path,
    n_components: int = 10,
    no_figures: bool = False,
    demo: bool = False,
) -> dict:
    """Full ancestry PCA pipeline with report output."""
    figures_dir = output_dir / "figures"
    tables_dir = output_dir / "tables"

    # Parse VCF
    print("Parsing VCF...")
    samples, geno_matrix, qc = load_genotypes(input_path)
    n_samples, n_variants = geno_matrix.shape
    print("  %d samples, %d of %d variants used" % (n_samples, n_variants, qc["variants_input"]))

    # Population assignments
    sample_pops, labels = assign_populations(pop_map_path, samples)
    qc.update(labels)
    for note in qc_warnings(qc):
        print("  Warning: %s" % note, file=sys.stderr)
    pop_counts = dict(Counter(sample_pops))
    pops = sorted(pop_counts.keys())
    print("  Populations: %s" % ", ".join(
        "%s (n=%d)" % (p, pop_counts[p]) for p in pops
    ))

    # PCA
    print("Computing PCA (%d components)..." % n_components)
    coords, explained_var = compute_pca(geno_matrix, n_components)
    actual_components = coords.shape[1]
    print("  PC1: %.1f%%  PC2: %.1f%%" % (
        explained_var[0] * 100,
        explained_var[1] * 100 if len(explained_var) > 1 else 0,
    ))

    # Save tables (nothing is written before the input has proved usable)
    tables_dir.mkdir(parents=True, exist_ok=True)
    if not no_figures:
        figures_dir.mkdir(exist_ok=True)
    coord_df = pd.DataFrame(
        coords,
        columns=["PC%d" % (i + 1) for i in range(actual_components)],
    )
    coord_df.insert(0, "sample_id", samples)
    coord_df.insert(1, "population", sample_pops)
    coord_df.to_csv(tables_dir / "pc_coordinates.csv", index=False)

    var_df = pd.DataFrame({
        "component": ["PC%d" % (i + 1) for i in range(len(explained_var))],
        "variance_explained": explained_var,
        "cumulative": np.cumsum(explained_var),
    })
    var_df.to_csv(tables_dir / "variance_explained.csv", index=False)

    # Figures
    figures_generated = False
    if not no_figures:
        print("Generating figures...")
        try:
            plot_pca_composite(
                coords, explained_var, sample_pops,
                figures_dir / "pca_composite.png",
            )
            figures_generated = True
        except ImportError as e:
            print("  Warning: %s — figures skipped." % e, file=sys.stderr)

    # Report
    print("Generating report...")
    report_text = generate_report(
        input_path=input_path,
        pop_map_path=pop_map_path,
        n_samples=n_samples,
        n_variants=n_variants,
        n_components=actual_components,
        explained_var=explained_var,
        pop_counts=pop_counts,
        output_dir=output_dir,
        figures_generated=figures_generated,
        qc=qc,
    )
    report_path = output_dir / "report.md"
    report_path.write_text(report_text, encoding="utf-8")

    # result.json
    write_result_json(
        output_dir=output_dir,
        skill="claw-ancestry-pca",
        version=VERSION,
        summary={
            "n_samples": n_samples,
            "n_variants": n_variants,
            "n_variants_input": qc["variants_input"],
            "n_populations": len(pop_counts),
            "n_components": actual_components,
            "pc1_variance": round(float(explained_var[0]) * 100, 2),
            "pc2_variance": round(float(explained_var[1]) * 100, 2) if len(explained_var) > 1 else 0,
        },
        data={
            "population_counts": pop_counts,
            "variance_explained": [round(float(v), 6) for v in explained_var],
            "reference_panel": None,
            "variants_excluded": qc["variants_excluded"],
            "high_missingness_samples": qc["high_missingness_samples"],
            "samples_not_in_map": qc["samples_not_in_map"],
            "label_source": qc["label_source"],
        },
        input_checksum=_sha256_file(input_path) if input_path.exists() else "",
    )

    # Reproducibility bundle
    cmd = ["python", "skills/claw-ancestry-pca/ancestry_pca.py"]
    if demo:
        cmd.append("--demo")
    else:
        cmd += ["--input", str(input_path)]
        if pop_map_path:
            cmd += ["--pop-map", str(pop_map_path)]
    cmd += ["--output", str(output_dir), "--n-components", str(n_components)]
    if no_figures:
        cmd.append("--no-figures")
    write_commands_sh(output_dir, shlex.join(cmd))
    env_path = write_environment_yml(
        output_dir, "clawbio-claw-ancestry-pca",
        pip_deps=["numpy", "pandas", "scikit-learn", "matplotlib"],
    )
    write_checksums(
        [report_path, output_dir / "result.json",
         tables_dir / "pc_coordinates.csv", tables_dir / "variance_explained.csv",
         figures_dir / "pca_composite.png", env_path],
        output_dir, anchor=output_dir,
    )

    print("\nDone.")
    print("  Report: %s" % report_path)
    if figures_generated:
        print("  Figures: %s" % figures_dir)

    return {
        "n_samples": n_samples,
        "n_variants": n_variants,
        "n_components": actual_components,
        "coords": coords,
        "explained_var": explained_var,
        "sample_pops": sample_pops,
        "pop_counts": pop_counts,
    }


def run_summary(
    input_path: Path,
    pop_map_path: Optional[Path],
    n_components: int = 10,
) -> str:
    """Quick text summary to stdout (no files written)."""
    samples, geno_matrix, qc = load_genotypes(input_path)
    n_samples, n_variants = geno_matrix.shape
    sample_pops, labels = assign_populations(pop_map_path, samples)
    qc.update(labels)
    pop_counts = dict(Counter(sample_pops))

    coords, explained_var = compute_pca(geno_matrix, n_components)

    lines = []
    lines.append("ANCESTRY DECOMPOSITION PCA")
    lines.append("")
    lines.append("Input: %s" % input_path.name)
    lines.append("Samples: %d" % n_samples)
    lines.append("Variants: %d used of %d in the VCF" % (n_variants, qc["variants_input"]))
    lines.append("Reference panel: none (axes describe only these samples)")
    lines.append("Populations: %d" % len(pop_counts))
    lines.append("")
    lines.append("== VARIANCE EXPLAINED ==")
    cum = 0.0
    for i in range(min(len(explained_var), 5)):
        pct = explained_var[i] * 100
        cum += pct
        lines.append("  PC%d: %.2f%% (cumulative: %.2f%%)" % (i + 1, pct, cum))
    lines.append("")
    lines.append("== POPULATION COUNTS ==")
    for pop in sorted(pop_counts.keys()):
        lines.append("  %s: %d" % (pop, pop_counts[pop]))
    for note in qc_warnings(qc):
        lines.append("")
        lines.append("WARNING: %s" % note)

    return "\n".join(lines)


# ===================================================================
# CLI
# ===================================================================


def main() -> None:
    parser = argparse.ArgumentParser(
        description="ClawBio Ancestry PCA: population structure from VCF genotype data"
    )
    parser.add_argument("--input", "-i", help="Input VCF file (.vcf or .vcf.gz)")
    parser.add_argument("--pop-map", "-p", default=None,
                        help="Population map CSV/TSV (columns: sample_id, population)")
    parser.add_argument("--output", "-o", default=None,
                        help="Output directory (enables full report + figures)")
    parser.add_argument("--demo", action="store_true",
                        help="Run with bundled demo data (50 samples, 5 pops)")
    parser.add_argument("--n-components", "-n", type=int, default=10,
                        help="Number of PCs to compute (default: 10)")
    parser.add_argument("--no-figures", action="store_true",
                        help="Skip figure generation")
    args = parser.parse_args()
    if args.n_components < 1:
        parser.error("--n-components must be at least 1")

    if args.demo:
        input_path = DEMO_VCF
        pop_map_path = DEMO_POP_MAP
    elif args.input:
        input_path = Path(args.input)
        pop_map_path = Path(args.pop_map) if args.pop_map else None
    else:
        parser.error("Provide --input or --demo")
        return

    if not input_path.exists():
        print("Error: input file not found: %s" % input_path, file=sys.stderr)
        sys.exit(1)

    try:
        if not args.output:  # stdout summary mode
            print(run_summary(input_path, pop_map_path, args.n_components))
            return
        run_analysis(
            input_path=input_path,
            pop_map_path=pop_map_path,
            output_dir=Path(args.output),
            n_components=args.n_components,
            no_figures=args.no_figures,
            demo=args.demo,
        )
    except ValueError as exc:
        print("Error: %s" % exc, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
