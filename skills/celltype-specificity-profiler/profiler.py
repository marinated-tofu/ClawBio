#!/usr/bin/env python
"""celltype-specificity-profiler — a ClawBio skill.

Given a gene, report how cell-type-specific its expression is across a
single-cell RNA-seq atlas: the tau specificity index, the expression
bimodality coefficient, and the cell types that drive the signal.

Implements two single-cell features from *The Virtual Biotech*
(Zhang et al. 2026, bioRxiv 10.64898/2026.02.23.707551):
  - tau cell-type specificity index (Yanai et al. 2005)
  - expression bimodality coefficient (skewness/kurtosis; psychometrics transfer)

Core math is factored into pure functions (compute_tau, bimodality_coefficient)
so it is importable and testable without I/O.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
from pathlib import Path
from typing import Sequence

import numpy as np

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.reproducibility import (  # noqa: E402
    write_checksums,
    write_commands_sh,
    write_environment_yml,
)

SKILL_NAME = "celltype-specificity-profiler"

# tau cut for the cell-type-specific vs broadly-expressed call. Zhang et al. 2026
# derived this as the midpoint of a K-means (k=2) split of their *trial-level* tau
# distribution (tau = 0.69, Extended Methods) — a cohort-specific boundary, NOT a
# universal threshold. Used here only as an interpretive default; tau itself is the
# primary, source-independent output.
TAU_THRESHOLD = 0.69
TAU_THRESHOLD_NOTE = (
    "cohort-specific K-means(k=2) midpoint of the trial-level tau distribution in "
    "Zhang et al. 2026 (tau=0.69); an interpretive default, not a universal cutoff"
)
LOW_EXPRESSION_FRACTION = 0.01
# Zhang et al. 2026 (Extended Methods) excludes cell types with <20 cells from tau,
# since per-cell-type means from tiny populations are unreliable and, through the
# max-normalization, can distort tau.
MIN_CELLS_FOR_TAU = 20
# Minimum number of cells with expression above 0 before a specificity verdict
# ("cell-type-specific" / "broadly expressed") is given at all. NOT a literature
# threshold: no source gives one. It is set equal to MIN_CELLS_FOR_TAU for a reason
# internal to this skill. Tau is fixed by the single largest cell-type mean; with
# fewer positive cells in the whole atlas than the number of cells this skill already
# requires before it trusts one cell-type mean (20), the verdict would rest on less
# evidence than the means it is computed from. One positive cell in 9,000 gives tau
# 1.0, which is arithmetically correct and says nothing about specificity. Tau, the
# positive-cell count and the per-cell-type table are still reported.
MIN_EXPRESSING_CELLS_FOR_VERDICT = MIN_CELLS_FOR_TAU
# Integer-valued expression this large is not log1p(CP10K) (whose ceiling is
# log1p(1e4) ~ 9.2): the matrix is probably counts, raw or normalised to a fixed
# total per cell and rounded.
RAW_COUNT_MAX_HINT = 20

# Trial-success priors from Zhang et al. 2026 (correlational, not causal). Odds
# ratios verified verbatim against the paper's Results: Phase I→II OR 1.27
# (95% CI 1.22–1.33); primary-endpoint OR 1.11 (95% CI 1.09–1.14).
TRIAL_PRIOR = {
    "note": "Odds ratios from Zhang et al. 2026 (bioRxiv 10.64898/2026.02.23.707551)",
    "phase_I_to_II_OR": 1.27,
    "primary_endpoint_OR": 1.11,
    "lower_AE_rate": True,
}


# --------------------------------------------------------------------------- #
# Pure functions (the algorithm). No I/O — importable for tests.
# --------------------------------------------------------------------------- #
def compute_tau(means: Sequence[float]) -> float:
    """Tau cell-type specificity index (Yanai et al. 2005).

        tau = sum_i (1 - x_i / x_max) / (n - 1)

    over n cell types, where x_i is the (non-negative) mean expression in cell
    type i. Returns a value in [0, 1]: 0 = ubiquitous, 1 = restricted to one
    cell type.
    """
    x = np.asarray(means, dtype=float)
    x = x[~np.isnan(x)]
    n = x.size
    if n < 2:
        return float("nan")
    x = np.clip(x, 0.0, None)
    x_max = x.max()
    if x_max <= 0:
        return 0.0
    return float(np.sum(1.0 - x / x_max) / (n - 1))


def bimodality_coefficient(values: Sequence[float]) -> float:
    """Sarle's bimodality coefficient over a set of values.

        BC = (skew^2 + 1) / (kurtosis + 3*(n-1)^2 / ((n-2)*(n-3)))

    where skew and kurtosis are the sample (bias-corrected, excess) statistics.
    Higher BC suggests a more bimodal ("on/off") distribution. Returns NaN when
    n < 4 (the correction term is undefined).
    """
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    n = v.size
    if n < 4:
        return float("nan")
    mean = v.mean()
    sd = v.std(ddof=1)
    if sd == 0:
        return float("nan")
    z = (v - mean) / sd
    # bias-corrected sample skewness (G1)
    g1 = (n / ((n - 1) * (n - 2))) * np.sum(z**3)
    # bias-corrected sample excess kurtosis (G2)
    g2 = ((n * (n + 1)) / ((n - 1) * (n - 2) * (n - 3))) * np.sum(z**4) - (
        3 * (n - 1) ** 2
    ) / ((n - 2) * (n - 3))
    denom = g2 + 3 * (n - 1) ** 2 / ((n - 2) * (n - 3))
    if denom == 0:
        return float("nan")
    return float((g1**2 + 1) / denom)


# --------------------------------------------------------------------------- #
# Atlas handling
# --------------------------------------------------------------------------- #
DEMO_GENE = "MS4A1"  # real B-cell marker — cell-type-specific in PBMCs


def _load_demo():
    """Load a small **real** public dataset as a stand-in for the expression
    matrix an upstream ClawBio skill (`scrna-embedding`) hands over in the chain.

    Uses scanpy's bundled, real pbmc3k 10x dataset (2,638 cells, 8 annotated
    cell types). No synthetic data. Returns (adata, gene, atlas_name).
    """
    import scanpy as sc

    proc = sc.datasets.pbmc3k_processed()  # real, cached after first download
    # .raw holds log-normalized (non-negative) expression for all genes;
    # .X in the processed object is z-scored (has negatives) and unsuitable for tau.
    adata = proc.raw.to_adata() if proc.raw is not None else proc
    adata.obs["cell_type"] = proc.obs["louvain"].astype(str).values
    return adata, DEMO_GENE, "pbmc3k (10x, real; scanpy bundled)"


def _resolve_cell_type_key(adata, requested: str | None) -> str:
    """Find the obs column holding cell-type labels.

    A column the user named explicitly is never silently replaced by another one:
    a misspelt --cell-type-key used to fall through to the first recognised name,
    so the run scored a different annotation without saying so.
    """
    if requested:
        if requested in adata.obs:
            return requested
        raise SystemExit(
            f"cell-type column {requested!r} not found in atlas obs. "
            f"Columns present: {', '.join(map(str, adata.obs.columns)) or 'none'}"
        )
    for candidate in ("cell_type", "celltype", "cell_type_name", "louvain", "leiden", "CellType"):
        if candidate in adata.obs:
            return candidate
    raise SystemExit(
        f"no cell-type column found in atlas obs ({list(adata.obs.columns)}); "
        "pass --cell-type-key"
    )


SYMBOL_COLUMNS = ("feature_name", "gene_symbols", "gene_symbol", "gene_name", "gene_names", "symbol")


def _resolve_gene(adata, gene: str) -> tuple[str, str | None]:
    """Resolve a gene symbol against the atlas var index, with a small alias map.

    Returns (name to index with, note). When the var index holds Ensembl IDs, the
    symbol columns CELLxGENE and 10x write (`feature_name`, `gene_symbols`, ...)
    are searched too. Fails loudly on a genuinely missing symbol, and on a name
    that occurs more than once, rather than returning zeros or a silently merged
    pair of columns.
    """
    names = list(map(str, adata.var_names))
    aliases = {"B7-H3": "CD276", "B7H3": "CD276", "CD276": "B7-H3"}
    alt = aliases.get(gene)
    for wanted in (gene, alt):
        if wanted is None:
            continue
        hits = [i for i, name in enumerate(names) if name == wanted]
        if len(hits) > 1:
            raise SystemExit(
                f"gene {wanted!r} occurs {len(hits)} times in the atlas var index, so its "
                "expression column is ambiguous. Call adata.var_names_make_unique() (or "
                "collapse the duplicates) and save the atlas again"
            )
        if hits:
            note = None if wanted == gene else f"resolved {gene} through the alias map as {wanted}"
            return wanted, note
    for column in SYMBOL_COLUMNS:
        if column not in adata.var.columns:
            continue
        symbols = [str(v) for v in adata.var[column].to_numpy()]
        for wanted in (gene, alt):
            if wanted is None:
                continue
            hits = [i for i, sym in enumerate(symbols) if sym == wanted]
            if len(hits) > 1:
                raise SystemExit(
                    f"gene {wanted!r} occurs {len(hits)} times in var[{column!r}], so its "
                    "expression column is ambiguous. Pick one feature and pass its var index name as --gene"
                )
            if hits:
                return names[hits[0]], (
                    f"the var index holds other identifiers, so {wanted} was matched in "
                    f"var[{column!r}] (var index name: {names[hits[0]]})"
                )
    raise SystemExit(
        f"gene {gene!r} not found in atlas var index "
        f"(checked alias {alt!r} and symbol columns {', '.join(SYMBOL_COLUMNS)}). "
        f"Available example symbols: {names[:5]}..."
    )


MISSING_LABELS = {"", "nan", "none", "n/a", "na", "null"}


def _label_values(adata, cell_type_key: str):
    """Cell-type labels as strings, plus the mask of cells whose label is missing.

    Missing labels used to raise `TypeError: '<' not supported between instances of
    'str' and 'float'` from sorting a set that mixed strings with NaN.
    """
    import pandas as _pd

    series = adata.obs[cell_type_key]
    missing = _pd.isna(series).to_numpy()
    labels = np.array([str(v) for v in series.to_numpy()], dtype=object)
    blank = np.array([str(v).strip().lower() in MISSING_LABELS for v in labels], dtype=bool)
    return labels, (missing | blank)


def _gene_column(adata, gene: str) -> np.ndarray:
    col = adata[:, gene].X
    if hasattr(col, "toarray"):
        col = col.toarray()
    col = np.asarray(col).astype(float)
    if col.ndim > 1 and col.shape[1] != 1:
        raise SystemExit(
            f"gene {gene!r} selects {col.shape[1]} columns of the atlas; var_names are not unique"
        )
    return col.ravel()


def _check_values(col: np.ndarray, gene: str) -> list[str]:
    """Refuse values tau cannot be computed on; warn about values that look like counts."""
    finite = col[np.isfinite(col)]
    if finite.size != col.size:
        raise SystemExit(
            f"the expression values of {gene!r} contain NaN or infinity; tau needs finite, "
            "non-negative, log-normalised values"
        )
    if finite.size and float(finite.min()) < -1e-8:
        raise SystemExit(
            f"the expression values of {gene!r} go down to {float(finite.min()):.4g}. Negative values "
            "mean the matrix is z-scored (scaled), and tau is only defined on non-negative expression: "
            "clipping them at 0 would invent a value. Use the log-normalised layer or .raw instead"
        )
    notes: list[str] = []
    whole = finite.size and bool(np.all(np.abs(finite - np.rint(finite)) <= 1e-6))
    if whole and finite.size and float(finite.max()) >= RAW_COUNT_MAX_HINT:
        notes.append(
            f"every value of {gene!r} is a whole number and the largest is {float(finite.max()):.0f}: this "
            "looks like counts (raw, or normalised to a fixed total per cell and rounded), not "
            "log-normalised expression. Cell types with deeper libraries then get higher means for "
            "reasons that have nothing to do with specificity. Normalise to 10,000 per cell and apply "
            "log1p first, and say that you did"
        )
    return notes


def _per_celltype_stats(adata, gene: str, cell_type_key: str = "cell_type"):
    """Return (stats sorted by mean descending, gene column, notes).

    Means are kept at full precision here; they are rounded only when the profile is
    written, because rounding first made tau depend on the unit of the matrix.
    """
    import numpy as _np

    col = _gene_column(adata, gene)
    notes = _check_values(col, gene)

    cell_types, missing = _label_values(adata, cell_type_key)
    if missing.any():
        notes.append(
            f"{int(missing.sum())} of {missing.size} cells have no cell-type label and were left out"
        )
        col = col[~missing]
        cell_types = cell_types[~missing]
    if col.size == 0:
        raise SystemExit("no cells with a cell-type label are left to profile")

    stats = []
    for ct in sorted(set(map(str, cell_types))):
        mask = cell_types == ct
        vals = col[mask]
        n_cells = int(mask.sum())
        expressing = vals > 0
        pct = float(expressing.mean()) if n_cells else 0.0
        stats.append(
            {
                "cell_type": ct,
                "mean_expr": float(vals.mean()) if n_cells else 0.0,
                "median_expr": float(_np.median(vals)) if n_cells else 0.0,
                "pct_expressing": pct,
                "n_cells": n_cells,
                "n_cells_expressing": int(expressing.sum()),
            }
        )
    stats.sort(key=lambda d: d["mean_expr"], reverse=True)
    return stats, col, notes


def profile_gene(adata, gene: str, atlas_name: str, cell_type_key: str = "cell_type"):
    """Compute the full profile dict (without the trial_prior block)."""
    stats, col, notes = _per_celltype_stats(adata, gene, cell_type_key)

    # tau is computed only over cell types with >= MIN_CELLS_FOR_TAU cells
    # (Zhang et al. 2026). Smaller cell types are still reported in
    # per_celltype_stats for transparency, just excluded from the tau means.
    tau_stats = [s for s in stats if s["n_cells"] >= MIN_CELLS_FOR_TAU]
    means = [s["mean_expr"] for s in tau_stats]
    tau = compute_tau(means)
    n_excluded = len(stats) - len(tau_stats)

    expressing_vals = col[col > 0]
    bc = bimodality_coefficient(expressing_vals)

    n_expressing = int(expressing_vals.size)
    frac_expressing = float((col > 0).mean()) if col.size else 0.0
    low_expression = frac_expressing < LOW_EXPRESSION_FRACTION

    # One verdict is given, or none, and the reason is named. Each branch below is a
    # case where a tau of 0.0 or 1.0 is arithmetically right and says nothing about
    # cell-type specificity.
    verdict: str | None = None
    if n_expressing == 0:
        interpretation = (
            "not detected in this atlas (no cell expresses the gene), so tau is undefined; "
            "this is not evidence that the gene is off in this tissue"
        )
        tau = float("nan")
    elif len(tau_stats) < 2:
        interpretation = (
            f"no specificity verdict: tau needs at least 2 cell types with "
            f"{MIN_CELLS_FOR_TAU} or more cells, and this atlas has {len(tau_stats)}"
        )
        tau = float("nan")
    elif n_expressing < MIN_EXPRESSING_CELLS_FOR_VERDICT:
        interpretation = (
            f"no specificity verdict: only {n_expressing} cell(s) express the gene, fewer than the "
            f"{MIN_EXPRESSING_CELLS_FOR_VERDICT} this skill requires. Tau is reported, but it is set by a "
            "cell-type mean that rests on fewer positive cells than a cell type needs to enter tau at all"
        )
    elif tau > TAU_THRESHOLD:
        verdict = "cell-type-specific"
        interpretation = f"cell-type-specific (tau > {TAU_THRESHOLD})"
    else:
        verdict = "broadly expressed"
        interpretation = "broadly expressed"

    # Cell types below MIN_CELLS_FOR_TAU are not ranked: tau ignores them, so naming
    # one as the top cell type contradicts the number next to it.
    top = [
        {
            "cell_type": s["cell_type"],
            "mean_expr": round(s["mean_expr"], 4),
            "pct_expressing": round(s["pct_expressing"], 4),
            "n_cells": s["n_cells"],
        }
        for s in tau_stats[:3]
    ]
    small = [
        {
            "cell_type": s["cell_type"],
            "mean_expr": round(s["mean_expr"], 4),
            "pct_expressing": round(s["pct_expressing"], 4),
            "n_cells": s["n_cells"],
        }
        for s in stats
        if s["n_cells"] < MIN_CELLS_FOR_TAU
    ]

    rounded_stats = [
        {
            **s,
            "mean_expr": round(s["mean_expr"], 4),
            "median_expr": round(s["median_expr"], 4),
            "pct_expressing": round(s["pct_expressing"], 4),
        }
        for s in stats
    ]

    return {
        "skill": SKILL_NAME,
        "gene": gene,
        "atlas": atlas_name,
        "tau": round(tau, 4) if not np.isnan(tau) else None,
        "tau_threshold": TAU_THRESHOLD,
        "tau_threshold_note": TAU_THRESHOLD_NOTE,
        "n_cell_types_used_for_tau": len(tau_stats),
        "n_cell_types_excluded_small": n_excluded,
        "bimodality_coefficient": round(bc, 4) if not np.isnan(bc) else None,
        "specificity_verdict": verdict,
        "interpretation": interpretation,
        "n_cells": int(col.size),
        "n_cells_expressing": n_expressing,
        "min_cells_expressing_for_verdict": MIN_EXPRESSING_CELLS_FOR_VERDICT,
        "low_expression": bool(low_expression),
        "top_cell_types": top,
        "small_cell_types_not_ranked": small,
        "per_celltype_stats": rounded_stats,
        "input_notes": notes,
    }


# --------------------------------------------------------------------------- #
# Reproducibility bundle
# --------------------------------------------------------------------------- #
def _write_reproducibility(out_dir: str, argv: Sequence[str], output_files):
    write_commands_sh(
        out_dir, shlex.join(["python", f"skills/{SKILL_NAME}/profiler.py", *argv])
    )
    env_path = write_environment_yml(
        out_dir,
        f"clawbio-{SKILL_NAME}",
        pip_deps=["scanpy", "anndata", "numpy>=1.23", "scipy>=1.9", "pandas>=2.0"],
    )
    write_checksums([*output_files, env_path], out_dir, anchor=out_dir)


def _write_csv(path: str, stats):
    import csv

    fields = [
        "cell_type",
        "mean_expr",
        "median_expr",
        "pct_expressing",
        "n_cells",
        "n_cells_expressing",
    ]
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in stats:
            writer.writerow(row)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="profiler.py",
        description="Per-gene cell-type specificity profiler (tau + bimodality).",
    )
    p.add_argument("--gene", type=str, default=None, help="HGNC symbol, e.g. MS4A1")
    p.add_argument(
        "--atlas",
        type=str,
        default=None,
        help="Path to an .h5ad expression matrix (in the chain: upstream scrna-embedding output)",
    )
    p.add_argument(
        "--cell-type-key",
        type=str,
        default=None,
        help="obs column holding cell-type labels (default: the first of cell_type, celltype, "
        "cell_type_name, louvain, leiden, CellType that the atlas has; a name given here must exist)",
    )
    p.add_argument("--tissue", type=str, default=None, help="Restrict to a tissue label")
    p.add_argument(
        "--trial-prior",
        action="store_true",
        help="Attach Zhang et al. 2026 trial-success odds ratios",
    )
    p.add_argument(
        "--demo",
        action="store_true",
        help="Run on a small REAL public dataset (scanpy pbmc3k) — no synthetic data",
    )
    p.add_argument(
        "--output",
        "--out",
        dest="out",
        type=str,
        default="./output",
        help="Output directory (--output is the ClawBio runner convention; --out is accepted too)",
    )
    p.add_argument(
        "--overwrite",
        action="store_true",
        help="allow writing into a non-empty output directory (refused by default)",
    )
    return p


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    args = build_parser().parse_args(argv)

    import anndata as ad

    if args.demo:
        adata, demo_gene, atlas_name = _load_demo()
        gene = args.gene or demo_gene
    else:
        if not args.atlas:
            raise SystemExit("--atlas is required unless --demo is given")
        if not args.gene:
            raise SystemExit("--gene is required unless --demo is given")
        if not os.path.exists(args.atlas):
            raise SystemExit(f"atlas not found: {args.atlas}")
        adata = ad.read_h5ad(args.atlas)
        atlas_name = str(adata.uns.get("atlas_name", os.path.basename(args.atlas)))
        gene = args.gene

    cell_type_key = _resolve_cell_type_key(adata, args.cell_type_key)

    if args.tissue:
        if "tissue" not in adata.obs:
            raise SystemExit("atlas has no 'tissue' column but --tissue was given")
        adata = adata[adata.obs["tissue"].astype(str) == args.tissue].copy()
        if adata.n_obs == 0:
            raise SystemExit(f"no cells with tissue == {args.tissue!r}")

    resolved, gene_note = _resolve_gene(adata, gene)
    profile = profile_gene(adata, resolved, atlas_name, cell_type_key)
    # report under the symbol the user asked for
    profile["gene"] = gene
    profile["gene_in_atlas"] = resolved
    if gene_note:
        profile["input_notes"] = [gene_note, *profile["input_notes"]]
    profile["cell_type_key"] = cell_type_key

    if args.trial_prior:
        if profile["specificity_verdict"] == "cell-type-specific":
            block = dict(TRIAL_PRIOR)
            block["lower_AE_rate"] = True
        else:
            # The odds ratios describe cell-type-specific targets. Attaching them to a
            # gene that did not get that verdict reads as a prediction for that gene.
            block = {
                "note": TRIAL_PRIOR["note"],
                "applies_to_this_gene": False,
                "reason": (
                    "the Zhang et al. 2026 odds ratios describe cell-type-specific targets "
                    f"(tau > {TAU_THRESHOLD}); this gene is "
                    f"{profile['specificity_verdict'] or 'without a specificity verdict'}, "
                    "so they are not attached"
                ),
            }
        profile["trial_prior"] = block

    out_dir = os.path.abspath(args.out)
    if os.path.isdir(out_dir) and os.listdir(out_dir) and not args.overwrite:
        raise SystemExit(
            f"output directory {out_dir} is not empty; choose a new directory or pass --overwrite"
        )
    os.makedirs(out_dir, exist_ok=True)
    profile_path = os.path.join(out_dir, "profile.json")
    csv_path = os.path.join(out_dir, "per_celltype.csv")

    with open(profile_path, "w") as fh:
        json.dump(profile, fh, indent=2)
    _write_csv(csv_path, profile["per_celltype_stats"])
    _write_reproducibility(
        out_dir,
        argv,
        [profile_path, csv_path],
    )

    for note in profile["input_notes"]:
        print(f"WARNING: {note}", file=sys.stderr)
    print(json.dumps(profile, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
