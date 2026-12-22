---
url: https://clawbio.ai/ClawBio/edit-link/docs/skills/rnaseq-de.md
description: >-
  Differential expression analysis for bulk RNA-seq and pseudo-bulk count
  matrices with QC, PCA, and contrast testing.
---

# RNA-seq Differential Expression&#x20;

> Differential expression analysis for bulk RNA-seq and pseudo-bulk count matrices with QC, PCA, and contrast testing.

| Field | Value |
| --- | --- |
| Status | Core |
| Maturity tier | cli-registered |
| Version | `0.1.0` |
| CLI alias | `rnaseq` |
| Demo | `python clawbio.py run rnaseq --demo` |
| License | MIT |
| Tags | Gene activity |
| Technical keywords | `rna-seq` `differential expression` `bulk` `pseudo-bulk` `transcriptomics` `DESeq2` `PyDESeq2` `QC` `PCA` |
| Has tests / demo | yes / yes |
| Chains with | [diff-visualizer](/skills/diff-visualizer) |

## Guide

Run differential expression analysis on bulk or pseudo-bulk RNA-seq count matrices using PyDESeq2. Specify a design formula and contrast to identify differentially expressed genes, generate volcano plots, and export ranked gene lists.

### Quick Demo

```bash
python3 skills/rnaseq-de/rnaseq_de.py \
  --demo \
  --output /tmp/rnaseq_de_demo
```

### CLI Reference

```bash
## Standard DE analysis
python3 skills/rnaseq-de/rnaseq_de.py \
  --counts <counts.csv> \
  --metadata <metadata.csv> \
  --formula "~ batch + condition" \
  --contrast "condition,treated,control" \
  --output <report_dir>

## Demo mode
python3 skills/rnaseq-de/rnaseq_de.py \
  --demo \
  --output /tmp/rnaseq_de_demo
```

| Argument     | Required | Description                                              |
| ------------ | -------- | -------------------------------------------------------- |
| `--counts`   | Yes\*     | Path to gene count matrix (CSV or TSV, genes as rows)    |
| `--metadata` | Yes\*     | Path to sample metadata (CSV or TSV)                     |
| `--formula`  | Yes\*     | DESeq2-style design formula (e.g. `~ batch + condition`) |
| `--contrast` | Yes\*     | Contrast specification: `factor,level,reference`         |
| `--output`   | Yes      | Output directory for report and figures                  |
| `--demo`     | No       | Run with built-in synthetic dataset                      |

\*Not required when using `--demo`.

### Output

* `report.md` -- DE analysis report with summary statistics
* `figures/` -- Volcano plot, MA plot, PCA of samples
* `tables/` -- Full DE results table, significant genes list (CSV)
* `commands.sh` -- Reproducibility script
* `checksums.sha256` -- Output verification

## Skill specification

This skill performs differential expression on bulk RNA-seq or pseudo-bulk count matrices.

## Core Capabilities

1. Input validation for count matrix and sample metadata
2. Pre-DE QC (library size, detected genes, low-count filtering)
3. PCA visualisation on normalized expression
4. Differential expression from formula + contrast
5. Volcano and MA plots
6. Markdown report with reproducibility files

## Input Contract

* Count matrix (`.csv` or `.tsv`): rows are genes, columns are samples, first column is gene identifier
* Metadata table (`.csv` or `.tsv`): one row per sample, must include `sample_id`
* Formula: e.g. `~ condition` or `~ batch + condition`
* Contrast: `factor,numerator,denominator` (e.g. `condition,treated,control`)

## Output Structure

```text
rnaseq_de_report/
├── report.md
├── result.json
├── figures/
│   ├── pca.png
│   ├── volcano.png
│   └── ma_plot.png
├── tables/
│   ├── qc_summary.csv
│   ├── normalized_counts.csv
│   └── de_results.csv
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Usage

```bash
python rnaseq_de.py \
  --counts counts.csv \
  --metadata metadata.csv \
  --formula "~ batch + condition" \
  --contrast "condition,treated,control" \
  --output report_dir
```

## Safety

* Local-only processing
* Warn before overwriting existing output
* Report-level disclaimer required
