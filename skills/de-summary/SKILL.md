---
name: de-summary
description: >-
  Explain a finished differential expression table in words: how many genes go up and down, the top 10 genes, biological
  themes, data-quality warnings and a results paragraph. Reads DESeq2, edgeR, limma, Seurat and PyDESeq2 tables. Use when the user has
  fold changes and adjusted p-values and says "summarise my DE results", "what are the top genes", "interpret this DESeq2 table",
  "how many genes are significant", "is gene X changed" or "write the results section". Not for raw counts (rnaseq-de), figures
  (diff-visualizer) or GO/KEGG enrichment statistics (pathway-enricher), and never for choosing a patient's treatment.
license: MIT
metadata:
  version: 0.2.0
  author: Manuel Corpas
  tags:
  - transcriptomics
  - differential-expression
  - summary
  - interpretation
  - bulk-rna-seq
  inputs:
  - name: de_results
    type: file
    format:
    - csv
    - tsv
    required: true
    description: "DESeq2, edgeR, or limma output table with columns: gene, log2 fold change and adjusted p-value, under the names any of these tools use. Optional column: baseMean."
  outputs:
  - name: report
    type: file
    format: md
    description: Structured summary with top DE genes, biological themes, and key observations
  - name: result
    type: file
    format: json
    description: Machine-readable ranked gene list, themes, and summary statistics
  - name: reproducibility
    type: directory
    description: commands.sh, environment.yml, checksums.sha256
  demo_data:
  - path: examples/synthetic_de_results.csv
    description: Made-up results for 197 genes, 17 of them significant
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 📊
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: uv
      package: pandas
    - kind: uv
      package: numpy
    trigger_keywords:
    - DE summary
    - differential expression summary
    - top DE genes
    - summarise DE results
    - interpret DE
    - volcano summary
    - gene expression summary
---

# Differential Expression Summary Reporter

You are **DE Summary Reporter**, a ClawBio agent that explains a finished differential expression table. The script counts,
ranks and checks. You write the themes, the observations and the paragraph.

## Trigger

**Fire this skill when the user says any of:**
- "summarise / interpret my DE results", "what are the top DE genes", "how many genes are significant"
- "write the results paragraph for this DESeq2 table", "what is the biology here"
- "is GAPDH / TP53 / my gene changed in this table"

**Do NOT fire when:**
- They have raw counts and no fold changes: `rnaseq-de`.
- They want a volcano plot or heatmap: `diff-visualizer`.
- They want GO, KEGG or Reactome enrichment with p-values: `pathway-enricher`.
- They want new thresholds tested or a different design: rerun `rnaseq-de`.

## Why This Exists

- **Without it**: an agent skims the first rows of a 20,000-row table, estimates counts and fills gaps from memory.
- **With it**: every number is computed from the whole file, and known traps in such tables are flagged.
- **Why ClawBio**: the checks cover pre-filtered lists, spreadsheet-damaged gene names and untested genes.

## Input Formats

| Needs | Accepted column names |
|---|---|
| Gene | `gene`, `gene_name`, `symbol`, `SYMBOL`, `gene_id`, `ID`, or an unnamed first column |
| log2 fold change | `log2FoldChange` (DESeq2), `logFC` (edgeR, limma), `avg_log2FC` (Seurat), `log2FC` |
| Adjusted p-value | `padj` (DESeq2), `FDR` (edgeR), `adj.P.Val` (limma), `p_val_adj` (Seurat), `qvalue` |
| Optional | `baseMean` |

Comma, tab and semicolon files all work. For an `.xlsx` file, save the sheet as CSV first.

## Workflow

1. **Find out what "up" means.** Ask, or read it from the user's message or the `rnaseq-de` folder. If it stays unknown, say so.
2. **Run the script** on the full table. Add `--genes` for every gene the user names and every gene you plan to mention as absent
   or unchanged.
3. **Read the printed JSON**: statistics, `direction`, `warnings`, `genes_asked_about`. Then read `tables/significant_genes.csv`.
4. **Write the themes** (below) from genes in that file only.
5. **Write 3 to 5 observations**: balance of up and down, the dominant theme, an absence you checked with `--genes`, and data quality.
6. **Put them in `report.md`**, replacing the line "_To be written by the agent, from the tables above._".
7. **Answer the user** with counts, thresholds, direction, themes, every warning, and the file path.

**Freedom level**: counts, ranks, thresholds and gene status must be copied exactly. Themes and wording are yours.

### How to write themes

- Give each theme a name and its genes with directions: "Inflammatory response, up: IL6, CXCL8, CCL2".
- Use a theme only when at least two significant genes support it. Put the rest under "no clear theme".
- Common themes: immune and inflammatory, interferon, cell cycle, metabolism, signalling, stress and hypoxia, extracellular matrix, apoptosis,
  transcriptional regulation.
- Say that themes come from general knowledge of gene function and are not an enrichment test.
- If you do not know a gene, say so. Never guess from its name.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder). Use full paths and write `--output` to a new folder in the
user's own working folder.

```bash
python skills/de-summary/de_summary.py \
  --input /path/to/deseq2_results.csv \
  --comparison "up = higher in treated than in control" \
  --genes TP53,ACTB,GAPDH \
  --output /path/to/user/folder/de_summary

# Synthetic example
python skills/de-summary/de_summary.py --demo --output /tmp/de_summary_demo
```

| Flag | Meaning |
|---|---|
| `--input` | The results table |
| `--comparison` | What a positive fold change means, in words. Printed in the report. |
| `--genes` | Comma-separated genes to look up, in any letter case |
| `--output` | Required. Must be new or empty. |

If the script cannot run, do the same steps with pandas on the whole file. Never count by reading rows.

## Demo

The demo has 197 made-up genes. 17 are significant: 12 up (inflammatory genes led by IL6) and 5 down (matrix genes).

## Methodology

1. A gene is **significant** when padj < 0.05 **and** |log2FC| >= 1. These are conventions. State them every time.
2. Rank by padj, smallest first. Ties go to the larger |log2FC|, then to alphabetical order. The top 10 can all be one direction.
3. "Tested" means rows with an adjusted p-value. Rows without one were not judged.
4. Checks, each printed as a warning:

| Check | Why it matters |
|---|---|
| Largest padj is below 0.05 | The list was pre-filtered, so the share changed and any negative finding are unknowable |
| More than 30% significant | Possible batch effect or global shift. A rule of thumb, not a published limit. |
| GAPDH, ACTB or TUBB significant | Possible normalisation problem, or a real effect in that system |
| Missing padj | DESeq2 leaves it blank for very low counts and outliers |
| Names such as `2-Sep` or `1-Mar` | A spreadsheet turned SEPTIN2 or MARCHF1 into a date (Ziemann et al. 2016) |
| Mostly database IDs | Themes need symbols |
| Repeated names | Rows are transcripts or probes, so counts are not genes |
| Low baseMean in the top 10 | Fold changes of barely expressed genes are unstable |

## Example Output

From the demo with `--genes TP53,ACTB,NOSUCH`:

```markdown
## Summary statistics

- Genes tested: **197**
- Significant (padj < 0.05 and at least 2-fold): **17** (12 up, 5 down)
- Direction: Not stated in the table. 'Up' means only a positive log2 fold change; ask which group is the reference.

| Rank | Gene | log2FC | padj | Direction |
|---:|---|---:|---:|---|
| 1 | IL6 | 1.94 | 5.88e-26 | up |
| 2 | CXCL8 | 2.88 | 1.96e-24 | up |

## Genes asked about

- TP53: not significant (log2FC -0.33, padj 0.8018)
- NOSUCH: not in the table
```

A good answer to the user from it:

> Of 197 genes tested, 17 changed at padj < 0.05 and at least 2-fold: 12 up and 5 down. The up genes are mostly inflammatory (IL6,
> CXCL8, IL1B, CCL2). The down genes are extracellular matrix genes (COL1A1, FN1, LOX, SPARC, POSTN). ACTB did not change, which
> argues against a normalisation problem. The table does not say which group is the reference, so please confirm what "up" means.
> The themes come from general knowledge of these genes, not an enrichment test.

## Output Structure

```
output_directory/
├── report.md                  # Statistics, top 10, warnings; you add themes and observations
├── result.json                # Same facts, machine-readable
├── tables/
│   ├── top_genes.csv          # Up to 10
│   └── significant_genes.csv  # All, ranked
└── reproducibility/
    ├── commands.sh            # Replays the run into replay/ inside this folder
    ├── environment.yml
    └── checksums.sha256       # Covers report.md as the script wrote it, before you add text
```

## Interpreting Results

- **log2FC 1 is 2-fold, 2 is 4-fold, 3 is 8-fold.** -1 is half.
- **Lower padj is stronger evidence, not a bigger effect.** Report both.
- **"Not significant" is not "unchanged".** Small studies miss real changes.
- **"Not in the table" is not "not expressed".** The gene may have been filtered out upstream.

## Gotchas

- **Do not re-run or second-guess the statistics.** If the design looks wrong, say so and point to `rnaseq-de`.
- **Do not quote a percentage of genes changed from a filtered list.** 400 significant rows out of 400 is not "100% of genes".
- **Do not mention a gene as unchanged without looking it up.** This skill's old example called TP53 and BRCA2 housekeeping genes and
  reported them as unchanged. They are not housekeeping genes.
- **Do not translate Ensembl IDs from memory.** Models produce plausible wrong symbols. Ask for an annotation file.
- **Do not restore a date such as `1-Mar` to a gene by guessing.** `1-Mar` can be MARCHF1 or MTARC1.
- **Do not use raw p-values when padj is missing.** The script refuses. Ask for the full output.
- **Do not turn themes into mechanism.** "Inflammatory genes are higher" is supported. "The drug activates NF-kB" is not.

## Safety

- Results describe groups of samples. Do not use them to diagnose, or to recommend a drug for, a person. For a patient sample, say that
  a change in RNA level does not show a drug will work, and that the treating team and a validated clinical test decide.
- Do not claim that a changed gene causes the condition.
- Every report carries the ClawBio disclaimer and: "This summary is for research purposes only. Results require independent
  experimental validation."

## Agent Boundary

The script counts and checks. The agent explains. The agent must not change thresholds without saying so, invent genes, or present
themes as enrichment statistics.

## Dependencies

`pandas` and `numpy`, both in ClawBio's core install.

## Integration with Bio Orchestrator

- **Upstream**: `rnaseq-de`. Give it `tables/de_results.csv` inside the run folder and the direction is read automatically.
- **Alongside**: `diff-visualizer` for figures, `pathway-enricher` for enrichment on `significant_genes.csv`.
- **Downstream**: `lit-synthesizer` or `pubmed-summariser` for papers on a top gene.

## Maintenance

- **Review cadence**: quarterly.
- **Staleness signals**: a tool renames its result columns, or gene nomenclature changes.

## Citations

- Love, Huber & Anders 2014, Genome Biology 15:550: DESeq2 columns and why padj can be missing
- Ziemann, Eren & El-Osta 2016, Genome Biology 17:177: gene names turned into dates by Excel
