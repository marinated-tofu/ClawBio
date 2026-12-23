#!/usr/bin/env python3
"""Count, rank and sanity-check a finished differential expression table.

The numbers come from here; the agent writes the biology (see SKILL.md). No statistic is
recomputed: the table's own fold changes and adjusted p-values are taken as given.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from clawbio.common.report import (  # noqa: E402
    generate_report_footer,
    generate_report_header,
    skill_version,
    write_result_json,
)
from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

DEMO = Path(__file__).resolve().parent / "examples" / "synthetic_de_results.csv"
RESEARCH_NOTE = (
    "This summary is for research purposes only. Results require independent experimental validation."
)

PADJ_CUTOFF = 0.05
LFC_CUTOFF = 1.0
# Above this share, "most genes do not change", which normalisation assumes, is doubtful.
HIGH_SHARE = 0.30
LOW_BASEMEAN = 10.0

# Column names written by DESeq2, edgeR, limma and Seurat, best first. A symbol beats an ID
# because themes need symbols; R leaves the first column of row names unnamed.
ALIASES = {
    "gene": ("gene", "gene_name", "gene_symbol", "symbol", "Symbol", "SYMBOL", "Gene", "genes",
             "gene_id", "Geneid", "ID", "Unnamed: 0"),
    "log2FC": ("log2FoldChange", "logFC", "log2FC", "avg_log2FC"),
    "padj": ("padj", "adj.P.Val", "FDR", "p_val_adj", "qvalue", "q_value"),
}
HOUSEKEEPING = {"GAPDH", "ACTB", "TUBB"}
# Excel turns SEPT2 or MARCH1 into a date (Ziemann, Eren & El-Osta 2016, Genome Biology 17:177).
EXCEL_DATE = re.compile(r"^(\d{1,2}-(Mar|Sep|Dec|Oct|Apr|Feb)|(Mar|Sep|Dec|Oct|Apr|Feb)-\d{1,2}|\d{4}-\d{2}-\d{2}.*)$", re.I)
DATABASE_ID = re.compile(r"^(ENS[A-Z]*[GT]\d{6,}(\.\d+)?|\d+|[NX][MR]_\d+(\.\d+)?)$")


def load_table(path: Path) -> tuple[pd.DataFrame, dict[str, str]]:
    """Return gene, log2FC, padj (and baseMean) plus which original column each came from."""
    # sep=None detects commas, tabs and semicolons, so a mislabelled .txt or .csv still loads.
    raw = pd.read_csv(path, sep=None, engine="python")
    raw.columns = [str(column).strip() for column in raw.columns]
    if raw.empty:
        raise ValueError("The table has no rows")
    source = {
        target: next((name for name in options if name in raw.columns), "")
        for target, options in ALIASES.items()
    }
    if not source["gene"] or not source["log2FC"]:
        raise ValueError(
            f"No gene or log2 fold change column found. Columns are: {', '.join(raw.columns)}"
        )
    if not source["padj"]:
        raise ValueError(
            "No adjusted p-value column (padj, FDR, adj.P.Val). Raw p-values cannot be used as they "
            "are: with thousands of genes, 5% of the unchanged ones pass p < 0.05 by chance. Ask for "
            "the full output of the differential expression tool."
        )
    if "cluster" in raw.columns and raw["cluster"].nunique() > 1:
        raise ValueError(
            "The table holds several clusters, each a separate comparison. Filter it to one cluster."
        )
    table = pd.DataFrame({"gene": raw[source["gene"]]})
    for target in ("log2FC", "padj"):
        table[target] = pd.to_numeric(raw[source[target]], errors="coerce").replace([np.inf, -np.inf], np.nan)
        lost = int((table[target].isna() & raw[source[target]].notna()).sum())
        if lost and target == "log2FC":
            raise ValueError(f"{lost} fold change value(s) in '{source[target]}' are not finite numbers")
    if "baseMean" in raw.columns:
        table["baseMean"] = pd.to_numeric(raw["baseMean"], errors="coerce")
    outside = table["padj"].dropna()
    if ((outside < 0) | (outside > 1)).any():
        raise ValueError(f"'{source['padj']}' has values outside 0 to 1, so it is not a p-value column")
    if table["padj"].notna().sum() == 0:
        raise ValueError(f"'{source['padj']}' has no numbers in it")
    table["gene"] = table["gene"].astype("string").str.strip()
    return table, source


def significant(table: pd.DataFrame) -> pd.DataFrame:
    """Genes passing both cut-offs: smallest padj first, then largest change, then name."""
    passed = table[(table["padj"] < PADJ_CUTOFF) & (table["log2FC"].abs() >= LFC_CUTOFF)].copy()
    passed["direction"] = np.where(passed["log2FC"] > 0, "up", "down")
    passed["_size"] = passed["log2FC"].abs()
    return passed.sort_values(["padj", "_size", "gene"], ascending=[True, False, True]).drop(columns="_size")


def find_warnings(table: pd.DataFrame, hits: pd.DataFrame) -> list[str]:
    notes: list[str] = []
    tested = table["padj"].notna()
    n_tested = int(tested.sum())
    names = table["gene"].fillna("")

    if table.loc[tested, "padj"].max() < PADJ_CUTOFF:
        notes.append(
            "Every row is already significant, so this looks like a pre-filtered list. The number of "
            "genes tested, the share that changed and any 'not significant' statement cannot be known from it."
        )
    elif len(hits) > HIGH_SHARE * n_tested:
        notes.append(
            f"{len(hits) / n_tested:.0%} of tested genes are significant (more than {HIGH_SHARE:.0%}). Check for a "
            "batch effect or a global expression shift, which normalisation assumes is absent."
        )
    housekeeping = sorted(HOUSEKEEPING & set(hits["gene"].fillna("").str.upper()))
    if housekeeping:
        notes.append(
            f"Housekeeping gene(s) {', '.join(housekeeping)} are significant. This can mean a normalisation problem."
        )
    missing = int((~tested).sum())
    if missing:
        notes.append(
            f"{missing} gene(s) have no adjusted p-value: they were not judged, which is not the same as unchanged."
        )
    dates = sorted({name for name in names if EXCEL_DATE.match(name)})
    if dates:
        notes.append(
            f"{len(dates)} gene name(s) were turned into dates by a spreadsheet ({', '.join(dates[:5])}). They cannot be "
            "identified from this file. Use the original output."
        )
    if names.map(lambda name: bool(DATABASE_ID.match(name))).mean() > 0.5:
        notes.append(
            "Genes are database IDs, not symbols. Map them to symbols with an annotation file before "
            "naming genes or themes; do not translate IDs from memory."
        )
    repeated = int(names[names != ""].duplicated().sum())
    if repeated:
        notes.append(f"{repeated} row(s) repeat a gene name (often transcripts or probes). Counts are rows, not genes.")
    blank = int((names == "").sum())
    if blank:
        notes.append(f"{blank} row(s) have no gene name.")
    if "baseMean" in table.columns:
        weak = hits.head(10).query("baseMean < @LOW_BASEMEAN")["gene"].tolist()
        if weak:
            notes.append(
                f"Top gene(s) with very low expression (baseMean below {LOW_BASEMEAN:g}): {', '.join(map(str, weak))}. "
                "Their fold changes are unstable."
            )
    return notes


def look_up(table: pd.DataFrame, genes: list[str]) -> list[dict]:
    """Status of named genes, so that nothing is said about a gene from memory."""
    found = []
    for gene in genes:
        rows = table[table["gene"].fillna("").str.upper() == gene.upper()]
        if rows.empty:
            found.append({"gene": gene, "status": "not in the table"})
        for row in rows.itertuples(index=False):
            if pd.isna(row.padj):
                status = "not judged (no adjusted p-value)"
            elif row.padj >= PADJ_CUTOFF:
                status = "not significant"
            elif abs(row.log2FC) < LFC_CUTOFF:
                status = "significant, but changes less than 2-fold"
            else:
                status = "significant, " + ("up" if row.log2FC > 0 else "down")
            found.append({
                "gene": str(row.gene), "status": status, "log2FC": float(row.log2FC),
                "padj": None if pd.isna(row.padj) else float(row.padj),
            })
    return found


def direction_statement(path: Path, comparison: str) -> str:
    """Which group 'up' refers to: as stated by the user, or by the rnaseq-de run beside the table."""
    if comparison:
        return comparison
    upstream = path.resolve().parent.parent / "result.json"
    if upstream.is_file():
        try:
            meaning = json.loads(upstream.read_text(encoding="utf-8"))["summary"]["positive_log2fc_means"]
            return f"Positive log2 fold change means {meaning} (from the rnaseq-de run)."
        except (KeyError, ValueError, TypeError):
            pass
    return "Not stated in the table. 'Up' means only a positive log2 fold change; ask which group is the reference."


def markdown_table(frame: pd.DataFrame) -> str:
    lines = ["| Rank | Gene | log2FC | padj | Direction |", "|---:|---|---:|---:|---|"]
    for rank, row in enumerate(frame.itertuples(index=False), 1):
        lines.append(f"| {rank} | {row.gene} | {row.log2FC:.2f} | {row.padj:.2e} | {row.direction} |")
    return "\n".join(lines)


def run(input_path: Path, output_dir: Path, comparison: str = "", genes: list[str] | None = None,
        demo: bool = False) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output folder '{output_dir}' is not empty. Choose a new --output.")
    table, source = load_table(input_path)
    hits = significant(table)
    top = hits.head(10)
    statistics = {
        "rows": len(table),
        "total_genes_tested": int(table["padj"].notna().sum()),
        "significant_genes": len(hits),
        "up_regulated": int((hits["direction"] == "up").sum()),
        "down_regulated": int((hits["direction"] == "down").sum()),
        "thresholds": {"padj_below": PADJ_CUTOFF, "abs_log2fc_at_least": LFC_CUTOFF},
    }
    summary = {
        "summary_statistics": statistics,
        "direction": direction_statement(input_path, comparison),
        "warnings": find_warnings(table, hits),
        "columns_read": source,
        "synthetic_demo": demo,
    }
    lookups = look_up(table, genes or [])

    tables = output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    hits.to_csv(tables / "significant_genes.csv", index=False)
    top.to_csv(tables / "top_genes.csv", index=False)

    body = ["## Summary statistics", ""]
    if demo:
        body[:0] = ["> **Synthetic demo data.** The values are made up.", ""]
    body += [
        f"- Genes tested: **{statistics['total_genes_tested']}**",
        f"- Significant (padj < {PADJ_CUTOFF} and at least 2-fold): **{len(hits)}** "
        f"({statistics['up_regulated']} up, {statistics['down_regulated']} down)",
        f"- Direction: {summary['direction']}",
        "", "## Top genes", "",
        markdown_table(top) if len(top) else "No gene passes both thresholds.",
    ]
    if summary["warnings"]:
        body += ["", "## Warnings", "", *(f"- {note}" for note in summary["warnings"])]
    if lookups:
        body += ["", "## Genes asked about", ""]
        for item in lookups:
            values = "" if "log2FC" not in item else f" (log2FC {item['log2FC']:.2f}, padj {item['padj']})"
            body.append(f"- {item['gene']}: {item['status']}{values}")
    body += ["", "## Biological themes and observations", "", "_To be written by the agent, from the tables above._",
             "", RESEARCH_NOTE]
    report = output_dir / "report.md"
    report.write_text(
        generate_report_header(
            "Differential Expression Summary", "de-summary", skill_version(__file__), [input_path]
        ) + "\n".join(body) + "\n" + generate_report_footer(),
        encoding="utf-8",
    )
    result = write_result_json(
        output_dir, "de-summary", skill_version(__file__), summary,
        {
            "top_10_genes": json.loads(top.to_json(orient="records")),
            "genes_asked_about": lookups,
            "disclaimer": RESEARCH_NOTE,
        },
    )
    args: list = ["--demo"] if demo else ["--input", ReproPath(input_path.resolve())]
    if comparison:
        args += ["--comparison", shlex.quote(comparison)]
    if genes:
        args += ["--genes", shlex.quote(",".join(genes))]
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            Path("skills/de-summary/de_summary.py"),
            [*args, "--output", ReproPath(output_dir / "replay", anchor="output_dir")],
            comment="Writes the replayed run to replay/ inside this report folder",
        ),
        repo_root=PROJECT_ROOT,
    )
    environment = write_environment_yml(
        output_dir, env_name="clawbio-de-summary", pip_deps=[], conda_deps=["pandas", "numpy"]
    )
    write_checksums(
        [report, result, environment, tables / "significant_genes.csv", tables / "top_genes.csv"],
        output_dir, anchor=output_dir,
    )
    return {**summary, "genes_asked_about": lookups, "output_dir": str(output_dir)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="DE results table (DESeq2, edgeR, limma, Seurat, PyDESeq2)")
    parser.add_argument("--output", type=Path, required=True, help="New folder for the report")
    parser.add_argument("--comparison", default="", help="What up means, e.g. 'up = higher in tumour than normal'")
    parser.add_argument("--genes", default="", help="Comma-separated genes to look up in the table")
    parser.add_argument("--demo", action="store_true", help="Use the bundled synthetic table")
    args = parser.parse_args()
    if not args.demo and not args.input:
        parser.error("give --input or --demo")
    genes = [gene.strip() for gene in args.genes.split(",") if gene.strip()]
    try:
        result = run(DEMO if args.demo else args.input, args.output, args.comparison, genes, args.demo)
    except (ValueError, OSError) as exc:
        sys.exit(f"ERROR: {exc}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
