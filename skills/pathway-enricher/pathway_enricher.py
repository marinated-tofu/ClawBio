#!/usr/bin/env python3
"""
pathway_enricher.py — ClawBio Pathway Enricher skill
=====================================================
Gene-set pathway enrichment analysis using the Enrichr REST API.
Queries KEGG, GO (BP/MF/CC), Reactome, and WikiPathways in a single run,
then produces publication-quality bubble/bar charts and a Markdown report.

Usage:
    # Demo mode (built-in AD gene set)
    python skills/pathway-enricher/pathway_enricher.py --demo

    # Run with a gene list file
    python skills/pathway-enricher/pathway_enricher.py \\
        --input my_genes.txt --output results/

    # Specify which databases to query
    python skills/pathway-enricher/pathway_enricher.py \\
        --input my_genes.txt --output results/ --databases kegg go_bp reactome
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from requests.exceptions import RequestException
from scipy.stats import false_discovery_control, hypergeom

# ---------------------------------------------------------------------------
# Optional visualisation stack
# ---------------------------------------------------------------------------
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import numpy as np
    import pandas as pd

    HAS_VIZ = True
except ImportError:
    HAS_VIZ = False

# ---------------------------------------------------------------------------
# Project root → clawbio.common
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger("pathway-enricher")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)

ENRICHR_BASE = "https://maayanlab.cloud/Enrichr"

# Library → friendly display name. Every id must be a libraryName Enrichr serves
# (GET {ENRICHR_BASE}/datasetStatistics); an unknown name is answered with {}.
LIBRARIES: dict[str, tuple[str, str]] = {
    "kegg": ("KEGG_2021_Human", "KEGG 2021 Human"),
    "go_bp": ("GO_Biological_Process_2023", "GO Biological Process 2023"),
    "go_mf": ("GO_Molecular_Function_2023", "GO Molecular Function 2023"),
    "go_cc": ("GO_Cellular_Component_2023", "GO Cellular Component 2023"),
    "reactome": ("Reactome_2022", "Reactome 2022"),
    "wikipathways": ("WikiPathway_2023_Human", "WikiPathways 2023"),
}

# Demo gene list — Alzheimer's Disease hallmark genes
DEMO_GENES: list[str] = [
    "APP", "APOE", "PSEN1", "PSEN2", "BIN1", "CLU",
    "TREM2", "ABCA7", "CR1", "MS4A6A", "PICALM", "SORL1",
    "EPHA1", "CD33", "CD2AP", "FERMT2", "SLC24A4", "RIN3",
    "INPP5D", "MEF2C", "NME8", "ZCWPW1", "CELF1", "HLA-DRB5",
    "PTK2B",
]

SKILL_VERSION = "0.2.0"
ENRICHR_KEYS = list(LIBRARIES)
LOCAL_KEY = "local"         # results computed here from a user's own .gmt file

ADJ_P_THRESHOLD = 0.05
TOP_N_PER_LIB = 15          # rows shown per library in report
RATE_LIMIT_DELAY = 0.5      # seconds between library queries


# ===========================================================================
# Enrichr API helpers
# ===========================================================================

class EnrichrLibraryError(RuntimeError):
    """Enrichr gave no result entry for the requested library."""


def _post_gene_list(genes: list[str], description: str = "ClawBio gene set") -> str:
    """Upload a gene list to Enrichr and return the userListId."""
    payload = {
        "list": (None, "\n".join(genes)),
        "description": (None, description),
    }
    resp = requests.post(
        f"{ENRICHR_BASE}/addList",
        files=payload,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    user_list_id = str(data["userListId"])
    logger.info("Uploaded gene list to Enrichr → userListId=%s", user_list_id)
    return user_list_id


def _query_library(user_list_id: str, library: str) -> list[dict[str, Any]]:
    """
    Query one Enrichr library and return a list of result dicts.

    Enrichr result row indices:
        0  rank
        1  term name
        2  p-value
        3  odds ratio (called z-score in Enrichr's old documentation)
        4  combined score = -ln(p-value) * odds ratio
        5  overlapping genes (list)
        6  adjusted p-value
        7  old p-value
        8  old adjusted p-value
    """
    url = f"{ENRICHR_BASE}/enrich"
    params = {"userListId": user_list_id, "backgroundType": library}
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if library not in data:
        # Enrichr answers a library name it does not serve with {} (HTTP 200).
        # Reading that as "no enriched terms" would report a silent false negative.
        raise EnrichrLibraryError(
            f"Enrichr returned no entry for library {library!r}; "
            "the name may be wrong or the library retired"
        )
    raw = data[library]
    results: list[dict[str, Any]] = []
    for row in raw:
        results.append(
            {
                "rank": row[0],
                "term": row[1],
                "pvalue": row[2],
                "odds_ratio": row[3],
                "combined_score": row[4],
                "genes": row[5],
                "adj_pvalue": row[6],
                "gene_count": len(row[5]),
            }
        )
    return results


def read_gmt(path: Path) -> dict[str, set[str]]:
    """Gene sets from a .gmt file: name, description, then genes, separated by tabs."""
    sets: dict[str, set[str]] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        fields = line.split("\t")
        # Enrichr library downloads append ",1.0" weights to each gene.
        genes = {field.split(",")[0].strip().upper() for field in fields[2:]} - {""}
        if len(fields) < 3 or not genes:
            raise GeneListError(f"{path.name} line {number} is not a gene set (name, description, genes, tab-separated)")
        if fields[0] in sets:
            raise GeneListError(f"{path.name} has two gene sets named {fields[0]!r}")
        sets[fields[0]] = genes
    if not sets:
        raise GeneListError(f"{path.name} has no gene sets")
    return sets


def run_local(genes: list[str], sets: dict[str, set[str]], background: set[str]) -> list[dict[str, Any]]:
    """One-sided hypergeometric (Fisher) test of each gene set, in Enrichr's result format.

    Only sets that share a gene with the list are tested, as Enrichr does. Benjamini-Hochberg
    then covers those sets. The odds ratio uses the Haldane-Anscombe correction (add 0.5), so
    it stays finite when every gene is in the set.
    """
    query = set(genes) & background
    rows: list[dict[str, Any]] = []
    for term, members in sets.items():
        members = members & background
        hits = query & members
        if not hits:
            continue
        a = len(hits)
        b, c = len(query) - a, len(members) - a
        d = len(background) - a - b - c
        pvalue = float(hypergeom.sf(a - 1, len(background), len(members), len(query)))
        odds = ((a + 0.5) * (d + 0.5)) / ((b + 0.5) * (c + 0.5))
        rows.append({
            "term": term, "pvalue": pvalue, "odds_ratio": odds,
            "combined_score": -math.log(max(pvalue, 1e-300)) * odds,
            "genes": sorted(hits), "gene_count": a,
        })
    if rows:
        for row, adjusted in zip(rows, false_discovery_control([row["pvalue"] for row in rows])):
            row["adj_pvalue"] = float(adjusted)
    rows.sort(key=lambda row: (row["pvalue"], row["term"]))
    return [{"rank": rank, **row} for rank, row in enumerate(rows, 1)]


def run_enrichr(
    genes: list[str], database_keys: list[str]
) -> tuple[dict[str, list[dict]], dict[str, str]]:
    """Upload genes to Enrichr and query the requested databases.

    Returns (results, failures). A library whose query failed has an empty list in
    results and its reason in failures, so a failure is never read as "no terms".
    """
    user_list_id = _post_gene_list(genes)
    results: dict[str, list[dict]] = {}
    failures: dict[str, str] = {}
    for key in database_keys:
        lib_id, lib_name = LIBRARIES[key]
        logger.info("Querying %s …", lib_name)
        try:
            rows = _query_library(user_list_id, lib_id)
            results[key] = rows
            logger.info("  → %d terms returned", len(rows))
        except Exception as exc:  # noqa: BLE001
            logger.warning("  ✗ %s failed: %s", lib_name, exc)
            results[key] = []
            failures[key] = str(exc)
        time.sleep(RATE_LIMIT_DELAY)
    return results, failures


# ===========================================================================
# Visualisation
# ===========================================================================

_PALETTE = [
    "#6366F1",  # indigo
    "#EC4899",  # pink
    "#10B981",  # emerald
    "#F59E0B",  # amber
    "#3B82F6",  # blue
    "#EF4444",  # red
]


def _make_bubble_chart(
    df: "pd.DataFrame",
    title: str,
    out_path: Path,
    top_n: int = 20,
) -> None:
    """Horizontal bubble chart: combined_score on x, term on y, bubble size = gene_count."""
    if df.empty:
        return

    plot_df = (
        df[df["adj_pvalue"] < ADJ_P_THRESHOLD]
        .sort_values("combined_score", ascending=False)
        .head(top_n)
    )
    if plot_df.empty:
        plot_df = df.sort_values("combined_score", ascending=False).head(top_n)
        title += " (none significant)"

    # Shorten long term names
    plot_df = plot_df.copy()
    plot_df["term_short"] = plot_df["term"].apply(
        lambda t: t[:55] + "…" if len(t) > 55 else t
    )
    plot_df = plot_df.sort_values("combined_score", ascending=True)

    fig, ax = plt.subplots(figsize=(12, max(4, 0.45 * len(plot_df))))
    scatter = ax.scatter(
        plot_df["combined_score"],
        range(len(plot_df)),
        s=plot_df["gene_count"] * 25,
        c=-np.log10(plot_df["adj_pvalue"].clip(lower=1e-300)),
        cmap="viridis",
        alpha=0.85,
        linewidths=0.5,
        edgecolors="white",
        zorder=3,
    )
    ax.set_yticks(range(len(plot_df)))
    ax.set_yticklabels(plot_df["term_short"], fontsize=9)
    ax.set_xlabel("Combined score (−ln p × odds ratio)", fontsize=11)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=14)
    ax.grid(axis="x", linestyle="--", alpha=0.4, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)

    cbar = plt.colorbar(scatter, ax=ax, pad=0.01)
    cbar.set_label("−log₁₀(adj. p-value)", fontsize=9)

    # Size legend
    sizes = [1, 5, 10]
    handles = [
        plt.scatter([], [], s=s * 25, c="#6366F1", alpha=0.8, label=f"{s} genes")
        for s in sizes
    ]
    ax.legend(
        handles=handles,
        title="Gene count",
        loc="lower right",
        fontsize=8,
        title_fontsize=8,
        framealpha=0.7,
    )

    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved bubble chart → %s", out_path)


def _make_bar_chart_summary(
    all_results: dict[str, list[dict]],
    database_keys: list[str],
    out_path: Path,
    top_n: int = 8,
) -> None:
    """Multi-panel horizontal bar chart: one panel per database, bars = −log₁₀(adj. p)."""
    panels = [k for k in database_keys if all_results.get(k)]
    if not panels:
        return

    n = len(panels)
    fig, axes = plt.subplots(1, n, figsize=(7 * n, 8), sharey=False)
    if n == 1:
        axes = [axes]

    for ax, key, color in zip(axes, panels, _PALETTE):
        _, lib_name = LIBRARIES[key]
        df = pd.DataFrame(all_results[key])
        if df.empty:
            ax.set_visible(False)
            continue

        sig = df[df["adj_pvalue"] < ADJ_P_THRESHOLD].sort_values("adj_pvalue").head(top_n)
        if sig.empty:
            sig = df.sort_values("adj_pvalue").head(top_n)

        sig = sig.copy()
        sig["term_short"] = sig["term"].apply(lambda t: t[:40] + "…" if len(t) > 40 else t)
        sig["neg_log_p"] = -np.log10(sig["adj_pvalue"].clip(lower=1e-300))
        sig = sig.sort_values("neg_log_p", ascending=True)

        bars = ax.barh(
            range(len(sig)),
            sig["neg_log_p"],
            color=color,
            alpha=0.85,
            edgecolor="white",
            linewidth=0.6,
        )
        ax.set_yticks(range(len(sig)))
        ax.set_yticklabels(sig["term_short"], fontsize=8)
        ax.set_xlabel("−log₁₀(adj. p-value)", fontsize=10)
        ax.set_title(lib_name, fontsize=11, fontweight="bold")
        ax.axvline(x=-np.log10(ADJ_P_THRESHOLD), color="red", linestyle="--", alpha=0.7, linewidth=1.2)
        ax.grid(axis="x", linestyle="--", alpha=0.35, zorder=0)
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle(
        "Top Pathways per Database  (only bars past the red line, adj. p = 0.05, are significant)",
        fontsize=13,
        fontweight="bold",
        y=1.01,
    )
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved bar summary → %s", out_path)


def _make_heatmap(
    all_results: dict[str, list[dict]],
    genes: list[str],
    database_keys: list[str],
    out_path: Path,
    top_n: int = 10,
) -> None:
    """Gene × pathway presence heatmap for top terms across all databases."""
    if not HAS_VIZ:
        return

    rows = []
    for key in database_keys:
        df = pd.DataFrame(all_results.get(key, []))
        if df.empty:
            continue
        sig = df[df["adj_pvalue"] < ADJ_P_THRESHOLD].head(top_n)
        if sig.empty:
            sig = df.head(3)
        for _, row in sig.iterrows():
            term_genes = [g.upper() for g in row["genes"]]
            for g in genes:
                rows.append({"pathway": row["term"][:40], "gene": g.upper(), "hit": int(g.upper() in term_genes)})

    if not rows:
        return

    df_heat = pd.DataFrame(rows)
    pivot = df_heat.pivot_table(index="gene", columns="pathway", values="hit", fill_value=0)
    # Keep only genes with at least one hit
    pivot = pivot[pivot.sum(axis=1) > 0]
    if pivot.empty:
        return

    fig, ax = plt.subplots(figsize=(min(24, 0.7 * len(pivot.columns) + 2), max(4, 0.35 * len(pivot))))
    im = ax.imshow(pivot.values, aspect="auto", cmap="YlOrRd", vmin=0, vmax=1)
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, rotation=45, ha="right", fontsize=7)
    ax.set_yticks(range(len(pivot)))
    ax.set_yticklabels(pivot.index, fontsize=8)
    ax.set_title("Gene × Top Pathway Membership Heatmap", fontsize=12, fontweight="bold")
    plt.colorbar(im, ax=ax, label="In pathway (1=yes, 0=no)")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved heatmap → %s", out_path)


# ===========================================================================
# Report generation
# ===========================================================================

def _fmt_genes(genes: list[str]) -> str:
    return ", ".join(f"`{g}`" for g in genes[:10]) + (
        f" … (+{len(genes) - 10} more)" if len(genes) > 10 else ""
    )


def _table_md(rows: list[dict], top_n: int = TOP_N_PER_LIB) -> str:
    """Best-ranked terms. A term past the threshold is marked, so it is not read as a finding."""
    if not rows:
        return "_No results returned._\n"
    header = "| Rank | Term | adj. p | Significant | Combined Score | Genes (overlap) |"
    sep = "|------|------|------|--------|----------------|-----------------|"
    lines = [header, sep]
    for r in rows[:top_n]:
        g_str = ", ".join(r["genes"][:6])
        if len(r["genes"]) > 6:
            g_str += f" +{len(r['genes'])-6}"
        lines.append(
            f"| {r['rank']} | {r['term'][:60]} | {r['adj_pvalue']:.2e} "
            f"| {'yes' if r['adj_pvalue'] < ADJ_P_THRESHOLD else 'no'} | {r['combined_score']:.1f} | {g_str} |"
        )
    return "\n".join(lines) + "\n"


def _figure_md(fig_path: Path, output_dir: Path, caption: str) -> str:
    rel = fig_path.relative_to(output_dir)
    return f"![{caption}]({rel})\n*{caption}*\n"


def build_report(
    genes: list[str],
    all_results: dict[str, list[dict]],
    database_keys: list[str],
    figures: dict[str, Path],
    output_dir: Path,
    run_ts: str,
    failures: dict[str, str] | None = None,
    top_n: int = TOP_N_PER_LIB,
    notes: list[str] | None = None,
) -> str:
    failures = failures or {}
    _, lib_names = zip(*[LIBRARIES[k] for k in database_keys]) if database_keys else ([], [])

    sig_counts = {
        k: sum(1 for r in all_results.get(k, []) if r["adj_pvalue"] < ADJ_P_THRESHOLD)
        for k in database_keys
        if k not in failures
    }
    total_sig = sum(sig_counts.values())
    source = (
        "local hypergeometric test, nothing sent online"
        if database_keys == [LOCAL_KEY]
        else "Enrichr (Ma'ayan Laboratory, Icahn School of Medicine at Mount Sinai)"
    )
    failed_names = [LIBRARIES[k][0] for k in database_keys if k in failures]

    sections = [
        f"# 🔬 Pathway Enrichment Report\n",
        f"**Generated:** {run_ts}  \n**Tool:** ClawBio Pathway Enricher v{SKILL_VERSION}  \n**Source:** {source}\n",
        f"> ⚠️ **Disclaimer:** {DISCLAIMER}\n",
        "---\n",
        "## Summary\n",
        f"| Parameter | Value |\n|-----------|-------|\n"
        f"| Gene list size | **{len(genes)} genes** |\n"
        f"| Databases queried | {', '.join(lib_names)} |\n"
        f"| Databases that failed (results missing) | {', '.join(failed_names) or 'none'} |\n"
        f"| Total significant pathways (adj. p < 0.05) | **{total_sig}** |\n",
        "\n**Input genes:** " + _fmt_genes(genes) + "\n",
        "---\n",
    ]

    if notes:
        sections.append("## Warnings\n\n" + "\n".join(f"- {note}" for note in notes) + "\n")

    # Summary figure
    if "bar_summary" in figures:
        sections.append("## Overview — Top Pathways per Database\n")
        sections.append(_figure_md(figures["bar_summary"], output_dir, "Top pathways per database. Bars short of the red line are not significant"))
        sections.append("\n")

    # Per-database sections
    for key in database_keys:
        _, lib_name = LIBRARIES[key]
        rows = all_results.get(key, [])
        sections.append(f"---\n\n## {lib_name}\n")
        if key in failures:
            sections.append(
                f"**Query failed:** {failures[key]}. These results are missing, "
                "not empty: do not read this as no enrichment.\n\n"
            )
            continue
        n_sig = sig_counts[key]
        sections.append(f"**Significant terms (adj. p < 0.05):** {n_sig}\n\n")
        if f"bubble_{key}" in figures:
            sections.append(_figure_md(figures[f"bubble_{key}"], output_dir, f"Bubble chart — {lib_name}"))
            sections.append("\n")
        sections.append("### Top Results\n\n")
        sections.append(_table_md(rows, top_n))
        sections.append("\n")

    # Heatmap
    if "heatmap" in figures:
        sections.append("---\n\n## Gene × Pathway Membership\n")
        sections.append(_figure_md(figures["heatmap"], output_dir, "Gene × pathway heatmap"))
        sections.append("\n")

    sections.append("---\n\n## Methods\n")
    if database_keys == [LOCAL_KEY]:
        method = (
            "One-sided hypergeometric test of each gene set against the stated background, "
            "computed on this machine. "
        )
    else:
        method = (
            "Enrichment computed by the [Enrichr API](https://maayanlab.cloud/Enrichr), which compares the list "
            "with the whole genome, not with the genes your experiment could detect. "
        )
    sections.append(
        method + "Combined score = −ln(p-value) × odds ratio. P-values are adjusted by Benjamini–Hochberg "
        f"within each database, not across databases. Significance threshold: adj. p < {ADJ_P_THRESHOLD}.\n"
    )
    sections.append("\n---\n\n> " + DISCLAIMER + "\n")

    return "\n".join(sections)


# ===========================================================================
# CSV writers
# ===========================================================================

def save_tables(
    all_results: dict[str, list[dict]],
    database_keys: list[str],
    tables_dir: Path,
) -> None:
    """Write per-library CSV files."""
    if not HAS_VIZ:
        # Write minimal CSVs without pandas
        for key in database_keys:
            rows = all_results.get(key, [])
            out = tables_dir / f"{key}_enrichment.csv"
            with out.open("w") as fh:
                fh.write("rank,term,pvalue,adj_pvalue,odds_ratio,combined_score,gene_count,genes\n")
                for r in rows:
                    genes_str = "|".join(r["genes"])
                    fh.write(
                        f"{r['rank']},{r['term']!r},{r['pvalue']},{r['adj_pvalue']},"
                        f"{r['odds_ratio']},{r['combined_score']},{r['gene_count']},{genes_str!r}\n"
                    )
        return

    for key in database_keys:
        rows = all_results.get(key, [])
        out = tables_dir / f"{key}_enrichment.csv"
        if not rows:
            pd.DataFrame(
                columns=["rank", "term", "pvalue", "odds_ratio", "combined_score", "genes", "adj_pvalue", "gene_count"]
            ).to_csv(out, index=False)
            continue
        df = pd.DataFrame(rows)
        df["genes"] = df["genes"].apply(lambda g: "|".join(g))
        df.to_csv(out, index=False)
        logger.info("Saved table → %s", out)


# ===========================================================================
# Result JSON
# ===========================================================================

def build_result_json(
    genes: list[str],
    all_results: dict[str, list[dict]],
    database_keys: list[str],
    run_ts: str,
    failures: dict[str, str] | None = None,
    notes: list[str] | None = None,
) -> dict[str, Any]:
    failures = failures or {}
    ok_keys = [k for k in database_keys if k not in failures]
    top_per_db: dict[str, Any] = {}
    for key in ok_keys:
        rows = all_results.get(key, [])
        sig = [r for r in rows if r["adj_pvalue"] < ADJ_P_THRESHOLD]
        top = (sig or rows)[:5]
        top_per_db[key] = [{"term": r["term"], "adj_pvalue": r["adj_pvalue"], "significant": r["adj_pvalue"] < ADJ_P_THRESHOLD, "combined_score": r["combined_score"], "genes": r["genes"]} for r in top]

    return {
        "tool": "pathway-enricher",
        "version": SKILL_VERSION,
        "run_timestamp": run_ts,
        "input_genes": genes,
        "databases_queried": database_keys,
        "libraries": {k: LIBRARIES[k][0] for k in database_keys},
        "failed_databases": failures,
        "warnings": notes or [],
        "top_results": top_per_db,
        "significant_counts": {
            k: sum(1 for r in all_results.get(k, []) if r["adj_pvalue"] < ADJ_P_THRESHOLD)
            for k in ok_keys
        },
        "significance_threshold": ADJ_P_THRESHOLD,
        "disclaimer": DISCLAIMER,
    }


# ===========================================================================
# Main entry point
# ===========================================================================

class GeneListError(ValueError):
    """The input cannot be read as a list of gene symbols."""


_GENE_HEADERS = ("gene", "gene_symbol", "symbol", "gene_name", "genes", "hgnc_symbol", "names", "gene_id", "geneid")
_PADJ_HEADERS = ("padj", "fdr", "adj.p.val", "p_val_adj", "pvals_adj", "qvalue")
_DATABASE_ID = re.compile(r"^(ENS[A-Z]*[GTP]\d{6,}(\.\d+)?|\d+|RS\d+|[NX][MR]_\d+(\.\d+)?)$")
# Spreadsheets turn SEPT2 and MARCH1 into dates (Ziemann et al. 2016, Genome Biology 17:177).
_EXCEL_DATE = re.compile(r"^(\d{1,2}-(MAR|SEP|DEC|OCT|APR|FEB)|\d{4}-\d{2}-\d{2}.*)$")
_SYMBOL = re.compile(r"^[A-Z0-9][A-Z0-9._@-]*$")


def _table_genes(lines: list[str], separator: str) -> tuple[list[str], list[str]] | None:
    """Genes from a results table, or None when the first line is not a table header."""
    rows = list(csv.reader(lines, delimiter=separator))
    header = [cell.strip().lower() for cell in rows[0]]
    column = next((header.index(name) for name in _GENE_HEADERS if name in header), None)
    if column is None:
        if any(name in header for name in (*_PADJ_HEADERS, "log2foldchange", "logfc")):
            raise GeneListError("This is a results table with no gene column. Name the gene column 'gene'.")
        return None
    padj = next((header.index(name) for name in _PADJ_HEADERS if name in header), None)
    body = [row for row in rows[1:] if len(row) > column and row[column].strip()]
    genes = [row[column].strip() for row in body]
    if padj is None:
        return genes, []

    def passes(row: list[str]) -> bool:
        try:
            return float(row[padj]) < ADJ_P_THRESHOLD
        except (ValueError, IndexError):
            return False

    kept = [row[column].strip() for row in body if passes(row)]
    note = (
        f"The input is a results table: {len(kept)} of {len(genes)} rows with {rows[0][padj].strip()} < {ADJ_P_THRESHOLD} "
        "were used, up and down genes together, with no fold-change cut-off."
    )
    return kept, [note]


def read_gene_list(path: Path) -> tuple[list[str], list[str]]:
    """Unique upper-case gene symbols from a list or a results table, plus warnings about them."""
    lines = [line for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip() and not line.startswith("#")]
    if not lines:
        return [], []
    separator = "\t" if "\t" in lines[0] else ","
    table = _table_genes(lines, separator)
    raw, notes = table if table else ([part for line in lines for part in re.split(r"[,;\s]+", line)], [])
    mouse_style = sum(bool(re.match(r"^[A-Z][a-z0-9]*[a-z][a-z0-9]*$", gene.strip())) for gene in raw)
    genes = list(dict.fromkeys(gene.strip().strip('"').upper() for gene in raw if gene.strip().strip('"')))
    if not genes:
        return [], notes

    ids = [gene for gene in genes if _DATABASE_ID.match(gene)]
    if len(ids) > len(genes) / 2:
        raise GeneListError(
            f"The input holds database IDs or numbers, not gene symbols (e.g. {', '.join(ids[:3])}). Gene sets use symbols, "
            "so these would match nothing. Convert them with an annotation file first."
        )
    bad = [gene for gene in genes if _DATABASE_ID.match(gene) or _EXCEL_DATE.match(gene) or not _SYMBOL.match(gene)]
    if bad:
        genes = [gene for gene in genes if gene not in set(bad)]
        notes.append(f"{len(bad)} entry(ies) are not gene symbols and were left out: {', '.join(bad[:8])}.")
    if any(_EXCEL_DATE.match(gene) for gene in bad):
        notes.append("Some names were turned into dates by a spreadsheet. Take them from the original file.")
    if mouse_style > len(raw) / 2:
        notes.append(
            "The symbols are written in mouse or rat style (Trem2). They were matched to human gene sets by name only, "
            "which misses genes named differently in human."
        )
    return genes, notes


def parse_gene_file(path: Path) -> list[str]:
    """Read a gene-list file (one per line, or comma-separated). Skip comments."""
    return read_gene_list(path)[0]


def read_background(path: Path) -> list[str]:
    """Every gene that was tested. A results table gives all its genes, whatever their p-value."""
    lines = [line for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip() and not line.startswith("#")]
    if not lines:
        raise GeneListError(f"{path.name} is empty")
    separator = "\t" if "\t" in lines[0] else ","
    rows = list(csv.reader(lines, delimiter=separator))
    header = [cell.strip().lower() for cell in rows[0]]
    column = next((header.index(name) for name in _GENE_HEADERS if name in header), None)
    if column is not None:
        return [row[column].strip().upper() for row in rows[1:] if len(row) > column and row[column].strip()]
    return [part.upper() for line in lines for part in re.split(r"[,;\s]+", line) if part]


def result_warnings(genes: list[str], results: dict[str, list[dict]], background: int | None) -> list[str]:
    notes: list[str] = []
    if len(genes) < 10:
        notes.append(f"Only {len(genes)} genes: one gene can make a term look enriched, and most real terms will be missed.")
    if len(genes) > 2000:
        notes.append(f"{len(genes)} genes is a large list. Broad terms will dominate. Use the strongest few hundred.")
    significant = [row for rows in results.values() for row in rows if row["adj_pvalue"] < ADJ_P_THRESHOLD]
    single = [row for row in significant if row["gene_count"] == 1]
    if single:
        notes.append(f"{len(single)} of {len(significant)} significant terms rest on one gene. Do not report those as pathways.")
    if not significant:
        notes.append("No term is significant. The tables show the best-ranked terms, which are not findings.")
    if background is None:
        notes.append(
            "Enrichr compares with the whole genome. If the genes came from a targeted panel or one tissue, that tissue's or panel's "
            "own biology will look enriched. Use --gmt with --background for a proper comparison."
        )
    return notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pathway_enricher",
        description="Gene-set pathway enrichment via Enrichr (KEGG, GO, Reactome, WikiPathways).",
    )
    parser.add_argument("--input", type=Path, help="Path to gene list file (.txt or .csv)")
    parser.add_argument("--output", type=Path, default=Path("output/pathway-enricher"), help="Output directory")
    parser.add_argument("--demo", action="store_true", help="Run with built-in Alzheimer's gene set")
    parser.add_argument(
        "--databases",
        nargs="+",
        choices=ENRICHR_KEYS,
        default=ENRICHR_KEYS,
        help="Databases to query (default: all)",
    )
    parser.add_argument("--gmt", type=Path, help="Gene sets in .gmt format: test locally and send nothing online")
    parser.add_argument(
        "--background", type=Path, help="With --gmt: every gene that could have been in the list (e.g. all tested genes)"
    )
    parser.add_argument("--top-n", type=int, default=TOP_N_PER_LIB, help="Top terms per library in report")
    args = parser.parse_args(argv)

    if bool(args.gmt) != bool(args.background):
        parser.error("--gmt and --background go together: a local test needs both the gene sets and the genes tested")
    notes: list[str] = []

    # ----- Resolve genes -------------------------------------------------------
    if args.demo:
        genes = list(DEMO_GENES)
        logger.info("Demo mode — using %d Alzheimer's disease hallmark genes", len(genes))
        if args.output == Path("output/pathway-enricher"):
            ts_str = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            args.output = Path(f"output/pathway-enricher-demo-{ts_str}")
    elif args.input:
        if not args.input.exists():
            logger.error("Input file not found: %s", args.input)
            return 1
        try:
            genes, notes = read_gene_list(args.input)
        except (GeneListError, UnicodeDecodeError) as exc:
            logger.error("%s: %s", args.input.name, exc)
            return 1
        logger.info("Parsed %d unique genes from %s", len(genes), args.input)
    else:
        parser.print_help()
        return 1

    if not genes:
        logger.error("No usable genes found in input. %s", " ".join(notes))
        return 1

    output_dir = args.output
    if output_dir.exists() and any(output_dir.iterdir()):
        logger.error("Output folder %s is not empty. Choose a new --output.", output_dir)
        return 1
    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    database_keys = args.databases
    background_size: int | None = None

    if args.gmt:
        # ----- Local test ------------------------------------------------------
        try:
            sets = read_gmt(args.gmt)
            background = set(read_background(args.background))
        except (GeneListError, OSError, UnicodeDecodeError) as exc:
            logger.error("%s", exc)
            return 1
        outside = [gene for gene in genes if gene not in background]
        if len(outside) == len(genes):
            logger.error("None of the genes are in the background. Check that both files use the same symbols.")
            return 1
        if outside:
            notes.append(f"{len(outside)} gene(s) are not in the background and were not tested: {', '.join(outside[:8])}.")
        background_size = len(background)
        notes.append(f"Background: {background_size} genes from {args.background.name}.")
        LIBRARIES[LOCAL_KEY] = (args.gmt.name, args.gmt.stem)
        database_keys = [LOCAL_KEY]
        all_results, failures = {LOCAL_KEY: run_local(genes, sets, background)}, {}
    else:
        # ----- Enrichr query ---------------------------------------------------
        logger.info("Submitting %d genes to Enrichr …", len(genes))
        try:
            all_results, failures = run_enrichr(genes, database_keys)
        except (RequestException, KeyError, ValueError) as exc:
            logger.error(
                "Enrichr could not be used (%s: %s). No enrichment was computed and nothing was written. "
                "Offline, use --gmt with --background.", type(exc).__name__, exc,
            )
            return 1

    if failures and len(failures) == len(database_keys):
        logger.error("Every Enrichr library query failed: %s", failures)
        return 1

    notes += result_warnings(genes, all_results, background_size)
    for folder in ("tables", "figures", "reproducibility"):
        (output_dir / folder).mkdir(parents=True, exist_ok=True)

    # ----- Tables --------------------------------------------------------------
    save_tables(all_results, database_keys, output_dir / "tables")

    # ----- Figures -------------------------------------------------------------
    figures: dict[str, Path] = {}
    if HAS_VIZ:
        import pandas as pd  # noqa: F811 (may not have been imported at top level)
        import numpy as np  # noqa: F811

        for key in database_keys:
            rows = all_results.get(key, [])
            if rows:
                df = pd.DataFrame(rows)
                fig_path = output_dir / "figures" / f"bubble_chart_{key}.png"
                _, lib_name = LIBRARIES[key]
                _make_bubble_chart(df, f"Pathways — {lib_name}", fig_path, top_n=20)
                figures[f"bubble_{key}"] = fig_path

        bar_path = output_dir / "figures" / "bar_chart_summary.png"
        _make_bar_chart_summary(all_results, database_keys, bar_path, top_n=8)
        if bar_path.exists():
            figures["bar_summary"] = bar_path

        heatmap_path = output_dir / "figures" / "heatmap_top_pathways.png"
        _make_heatmap(all_results, genes, database_keys, heatmap_path, top_n=6)
        if heatmap_path.exists():
            figures["heatmap"] = heatmap_path
    else:
        logger.warning("matplotlib/numpy/pandas not installed — skipping figures. Install with: pip install matplotlib numpy pandas")

    # ----- Markdown report -----------------------------------------------------
    report_md = build_report(genes, all_results, database_keys, figures, output_dir, run_ts,
                             failures=failures, top_n=args.top_n, notes=notes)
    (output_dir / "report.md").write_text(report_md)
    logger.info("Saved report → %s/report.md", output_dir)

    # ----- result.json ---------------------------------------------------------
    result = build_result_json(genes, all_results, database_keys, run_ts, failures=failures, notes=notes)
    (output_dir / "result.json").write_text(json.dumps(result, indent=2))

    # ----- Reproducibility pack ------------------------------------------------
    command: list[Any] = ["--demo"] if args.demo else ["--input", ReproPath(args.input.resolve())]
    if args.gmt:
        command += ["--gmt", ReproPath(args.gmt.resolve()), "--background", ReproPath(args.background.resolve())]
    else:
        command += ["--databases", *database_keys]
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/pathway-enricher/pathway_enricher.py"),
            args=[*command, "--top-n", str(args.top_n), "--output", ReproPath(output_dir / "replay", anchor="output_dir")],
            comment="Writes the replayed run to replay/ inside this folder",
        ),
        repo_root=_PROJECT_ROOT,
    )
    environment = write_environment_yml(
        output_dir,
        env_name="clawbio-pathway-enricher",
        pip_deps=["requests>=2.28", "matplotlib>=3.5", "numpy>=1.23", "pandas>=1.5", "scipy>=1.11"],
    )
    write_checksums(
        [output_dir / "report.md", output_dir / "result.json", environment]
        + sorted((output_dir / "tables").glob("*.csv")) + sorted((output_dir / "figures").glob("*.png")),
        output_dir,
        anchor=output_dir,
    )

    # ----- Done ----------------------------------------------------------------
    logger.info("✅  Pathway enrichment complete → %s", output_dir)
    print(f"\n✅  Done! Results written to: {output_dir}")
    print(f"    report.md  |  tables/  |  figures/  |  result.json")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
