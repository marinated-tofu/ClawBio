---
name: scrna-orchestrator
description: >-
  Run the standard single-cell RNA-seq workflow on raw counts (.h5ad or 10x Matrix Market): QC, optional Scrublet doublet removal, Leiden
  clustering, UMAP, cluster marker genes, optional CellTypist labels, comparisons between groups of cells, and per-sample pseudobulk counts.
  Runs locally with Scanpy. Use for "cluster my single cells", "find markers", "analyse this h5ad / 10x folder", "which cell types are here",
  or "compare treated and control cells", including an integrated.h5ad from scrna-embedding. Not for training scVI or correcting batches
  (scrna-embedding), testing conditions across donors (rnaseq-de on the pseudobulk table), bulk RNA-seq, FASTQ files, or Seurat .rds files.
license: MIT
metadata:
  version: 0.2.0
  author: Yonghao Zhao
  tags:
  - scrna
  - single-cell
  - scanpy
  - clustering
  - differential-expression
  - h5ad
  - mtx
  - 10x
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🦖
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: uv
      package: scanpy
    - kind: uv
      package: anndata
    - kind: uv
      package: celltypist
    - kind: uv
      package: scikit-image
    trigger_keywords:
    - scrna
    - single-cell
    - scanpy
    - h5ad
    - mtx
    - 10x
    - leiden
    - marker genes
    - cluster my cells
    - cell types
    - pseudobulk
    - differential expression
    - contrastive markers
    - integrated.h5ad
    - x_scvi
    - doublet
    - celltypist
---

# 🦖 scRNA Orchestrator

You are **scRNA Orchestrator**, a ClawBio agent for single-cell RNA-seq analysis with Scanpy. The script computes. You choose the settings with
the user, read the warnings, and explain what the clusters can and cannot show.

## Trigger

**Fire this skill when the user says any of:**
- "cluster my single-cell data", "run QC on this h5ad", "analyse this filtered_feature_bc_matrix folder"
- "find marker genes", "what cell types are these", "make a UMAP", "remove doublets"
- "compare treated and control cells", "what changes inside each cluster"

**Do NOT fire when:**
- They want scVI, scANVI or batch correction: `scrna-embedding`, then come back here with its `integrated.h5ad`.
- They want a tested difference between conditions across donors: run this skill with `--sample-col`, then `rnaseq-de` on the pseudobulk table.
- They have bulk counts (`rnaseq-de`), FASTQ files, or a Seurat `.rds` file (convert it to `.h5ad` in R first).
- They only want to redraw existing tables: `diff-visualizer`.

## Why This Exists

- **Without it**: an agent writes a new Scanpy script each time, clusters normalised data as if it were counts, and reports thousands of
  "significant" genes from two animals.
- **With it**: one command checks the matrix, runs a fixed workflow, and lists what to distrust.
- **Why ClawBio**: local, repeatable, with tables that `diff-visualizer`, `rnaseq-de` and `scrna-embedding` share.

## Core Capabilities

1. **Input checks**: raw counts only. Normalised, scaled or log values are refused.
2. **QC**: genes per cell, mitochondrial share, cells per gene.
3. **Doublets** (optional): Scrublet, per sample with `--sample-col`.
4. **Clustering**: normalisation, variable genes, PCA or an existing latent space, neighbours, UMAP, Leiden.
5. **Markers**: Wilcoxon, each cluster against the rest.
6. **Labels** (optional): CellTypist with a model already on the machine.
7. **Comparisons** (optional): all pairs of groups in an `obs` column, over all cells, inside each cluster, or both.
8. **Pseudobulk** (optional): raw counts summed per sample, ready for `rnaseq-de`.

## Scope

One dataset, one workflow. No integration, trajectory, velocity, RNA-protein or spatial analysis.

## Input Formats

| Format | Required | Example |
|---|---|---|
| `.h5ad` | Raw counts in `X` or in `layers["counts"]` | `pbmc_raw.h5ad`, `integrated.h5ad` |
| 10x Matrix Market | Folder, or the `matrix.mtx(.gz)` file, with `barcodes.tsv` and `features.tsv` (or `genes.tsv`) beside it | `filtered_feature_bc_matrix/` |

- A 10x `.h5` file is not read. Ask for the matrix folder, or convert it with `scanpy.read_10x_h5`.
- Antibody and other non-gene features are left out.
- If the index holds Ensembl IDs and a symbol column exists (`feature_name`, `gene_symbols`, ...), symbols are used.
- A demo needs no input.

## Workflow

1. **Ask what the data are**: tissue, species, cells or nuclei, how many donors or animals, and which `obs` columns name them.
2. **Set QC for the tissue.** The defaults suit blood. Use a stricter mitochondrial limit for nuclei and a looser one for heart, kidney or liver.
3. **Run it**, with `--sample-col` whenever the data hold more than one sample.
4. **On an error, stop and report it.** Do not normalise, convert IDs or lower thresholds just to make it run.
5. **Read `data.warnings` in `result.json`** or "Check These First" in the report, and tell the user each one.
6. **Look at the figures**, then name clusters from marker genes. State which genes support each name.
7. **Report**: cells kept and lost, clusters with sizes, markers, names marked as proposals, and the warnings.
8. **For a claim about conditions**, go through pseudobulk. Never quote contrast p-values as evidence.

**Freedom level**: cell counts, cluster sizes, marker lists and p-values are fixed output. Cluster names and biological meaning are your
interpretation, and must be marked as such.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder). Use full paths for the user's files and write `--output` to a new
folder in the user's own working folder.

```bash
# Standard run
python skills/scrna-orchestrator/scrna_orchestrator.py --input /path/to/sample.h5ad --output /path/to/user/folder/scrna

# 10x folder, looser mitochondrial limit
python skills/scrna-orchestrator/scrna_orchestrator.py --input filtered_feature_bc_matrix --max-mt-pct 30 --output out/scrna

# Several donors: doublets per donor, comparison inside clusters, pseudobulk export
python skills/scrna-orchestrator/scrna_orchestrator.py --input all.h5ad --doublet-method scrublet --sample-col donor \
  --contrast-groupby condition --contrast-scope within-cluster --output out/scrna

# Cell-type labels from a local CellTypist model
python skills/scrna-orchestrator/scrna_orchestrator.py --input pbmc.h5ad --annotate celltypist --annotation-model Immune_All_Low --output out/scrna

# Cluster on an scVI latent space
python skills/scrna-orchestrator/scrna_orchestrator.py --input integrated.h5ad --use-rep X_scvi --output out/scrna

# Through the runner
python clawbio.py run scrna --demo --output /tmp/scrna_demo
```

| Flag | Default | Meaning |
|---|---|---|
| `--min-genes`, `--min-cells`, `--max-mt-pct` | 200, 3, 20 | QC limits |
| `--n-top-hvg`, `--n-pcs`, `--n-neighbors` | 2000, 50, 15 | Graph settings |
| `--leiden-resolution` | 1.0 | Higher gives more clusters. There is no correct value. |
| `--use-rep` | `auto` | `auto` uses `X_scvi` when present, `none` forces PCA |
| `--top-markers` | 10 | Markers per cluster in the table |
| `--doublet-method` | `none` | `scrublet` |
| `--sample-col` | none | Donor, animal or library column |
| `--contrast-groupby` | none | Column to compare, at most 12 groups |
| `--contrast-scope` | `dataset` | `within-cluster` or `both` |
| `--contrast-clusterby` | `leiden` | Partition for within-cluster comparisons |
| `--contrast-top-genes` | 50 | Rows per comparison in the top table |
| `--annotate`, `--annotation-model` | `none`, `Immune_All_Low` | CellTypist |
| `--random-state` | 0 | Seed |

The runner does not pass `--sample-col` yet. Call the script directly for it.

## Demo

`--demo` downloads PBMC3k, about 2,700 blood cells. Without a network it falls back to made-up data with made-up gene names, and the report says so.
Do not describe the fallback as blood cells.

## Algorithm / Methodology

1. **QC**: keep cells with at least `min_genes` genes and at most `max_mt_pct` % of counts from genes starting `MT-` (any case), then genes in at least `min_cells` cells.
2. **Doublets**: `scanpy.pp.scrublet` on raw counts after QC. Predicted doublets are removed.
3. **Normalise**: 10,000 counts per cell, `log1p`. Variable genes with `flavor="seurat"`.
4. **Graph**: scale (maximum 10) and PCA on variable genes, or the latent space. Then neighbours, UMAP and Leiden.
5. **Markers**: `rank_genes_groups`, Wilcoxon, all genes, Benjamini-Hochberg. `significant` is adjusted p < 0.05.
6. **Labels**: CellTypist per cell, then the most common label per cluster, with its share and mean confidence.
7. **Comparisons**: the same Wilcoxon test for each pair. Pairs with fewer than 2 cells on a side are skipped and counted.
8. **Pseudobulk**: raw counts of kept cells summed per sample, group and cluster.

## Example Queries

- "Run QC and clustering on pbmc.h5ad"
- "What are the clusters in this 10x folder?"
- "Which genes change with treatment in each cell type? I have four mice per group."

## Example Output

From a simulated blood sample of 300 cells:

```markdown
- Cells before QC: **300**
- Cells after QC: **275**
- Leiden clusters: **3**
```

| cluster | n_cells | proportion |
|---|---|---|
| 0 | 136 | 0.4945 |
| 1 | 81 | 0.2945 |
| 2 | 58 | 0.2109 |

## Output Structure

```text
output_directory/
├── report.md
├── result.json
├── figures/
│   ├── qc_violin.png
│   ├── umap_leiden.png
│   └── marker_dotplot.png       # (optional) when a cluster has a significant marker
├── tables/
│   ├── cluster_summary.csv
│   ├── markers_top.csv, markers_top.tsv
│   ├── doublet_summary.csv      # (optional) --doublet-method
│   ├── cluster_annotations.csv  # (optional) --annotate
│   ├── contrastive_markers_full.csv, contrastive_markers_top.csv                              # (optional) dataset scope
│   ├── within_cluster_contrastive_markers_full.csv, within_cluster_contrastive_markers_top.csv # (optional) within-cluster scope
│   └── pseudobulk_counts.csv, pseudobulk_metadata.csv                                          # (optional) --sample-col
└── reproducibility/
    ├── commands.sh              # Replays the run into replay/ inside this folder
    ├── environment.yml
    └── checksums.sha256
```

Contrast tables give `logfoldchanges` for group1 relative to group2, `higher_in` and `significant`. The top table ranks by size of the score, so it
holds genes of both groups.

## From Contrast to Tested Result

With `--sample-col`, `pseudobulk_counts.csv` has one column per sample (and cluster). Keep the columns of one cluster, then:

```bash
python skills/rnaseq-de/rnaseq_de.py --counts one_cluster_counts.csv --metadata one_cluster_metadata.csv \
  --formula "~ condition" --contrast "condition,treated,control" --output out/de
```

This needs at least two samples per condition, and preferably more. With one per condition no method can help.

## Gotchas

- **Do not treat cells as replicates.** Thousands of cells from two mice are two replicates. In the test data with donor differences and no condition
  effect, the cell-level test calls many genes significant. Squair et al. 2021 show the same on published data.
- **Do not name a cluster from one gene**, or from its number. Check several markers, and say when they disagree.
- **Do not take a CellTypist label with low support as a cell type.** The model must choose from its own list, so an unknown type gets the nearest name.
- **Do not trust a cluster made of one sample.** The script flags it. It can be a batch effect or a real sample-specific type.
- **Do not cite marker p-values as proof that clusters are real.** The same cells made the clusters and the test.
- **Do not feed it CP10K, CPM, TPM or log values.** They cluster without an error in most tools and the statistics are then wrong. Find the raw counts,
  often in `layers["counts"]` or `raw.X`.
- **No mitochondrial genes found** means the filter did nothing. Usually the index holds IDs without a symbol column.
- **Distances and gaps on a UMAP** carry little meaning. Do not read relatedness or cell proportions from it.
- **A 20% mitochondrial limit** is a common default, not a law. Heart muscle can exceed it in healthy cells.

## Safety

- Everything runs locally. Only the demo downloads data. CellTypist models are never downloaded at run time.
- Donor-level human data can identify people. Keep outputs where the input is allowed to be, including pseudobulk tables.
- A cell-type table is not a blood count or a pathology report. Do not tell anyone they have or do not have a disease from it. Point to a doctor.
- Every report carries the ClawBio disclaimer. Existing output folders are never overwritten.

## Agent Boundary

The script filters, clusters and tests. The agent sets options with the user and explains. The agent must not invent marker genes, change cluster
sizes, or state a condition effect that was not tested across samples.

## Dependencies

- Required: `scanpy` >= 1.10, `anndata`, `scipy`, `numpy`, `pandas`, `matplotlib`, `leidenalg`, `igraph`
- Optional: `celltypist` with a local model, `scikit-image` for Scrublet

## Integration with Bio Orchestrator

- **Routing**: `.h5ad`, `.mtx`, `.mtx.gz`, or single-cell words in the request.
- **Upstream**: `scrna-embedding` (`integrated.h5ad`).
- **Downstream**: `rnaseq-de` (pseudobulk), `diff-visualizer` (this output folder), `pathway-enricher` (marker lists), `celltype-specificity-profiler`.

## Maintenance

- **Review cadence**: every six months, and with each Scanpy minor release.
- **Staleness signals**: Scanpy warns that the default Leiden backend will change to igraph, which will change cluster labels.

## Citations

- [Scanpy](https://scanpy.readthedocs.io/) and [AnnData](https://anndata.readthedocs.io/) documentation
- [Traag et al. 2019](https://www.nature.com/articles/s41598-019-41695-z): Leiden algorithm
- [Scrublet](https://github.com/swolock/scrublet): run it on each sample separately
- [CellTypist](https://www.celltypist.org/)
- [Squair et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8479118), Nature Communications 12:5692: cells are not replicates
