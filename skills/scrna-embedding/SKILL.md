---
name: scrna-embedding
description: >-
  Train scVI or scANVI on raw single-cell counts (.h5ad or 10x Matrix Market) to get a latent embedding and to integrate batches, donors or
  runs, with mixing diagnostics and an integrated.h5ad for scrna-orchestrator. Runs locally with scvi-tools. Use for "integrate my samples",
  "batch correction", "run scVI", "scANVI with my labels", "latent embedding", or "my clusters split by donor". Not for ordinary clustering
  or markers of one sample (scrna-orchestrator), checking an existing embedding for leakage (scrna-embedding-audit), testing genes between
  conditions (rnaseq-de), protein or ATAC data, or correcting bulk RNA-seq.
license: MIT
metadata:
  version: 0.2.0
  author: Yonghao Zhao
  tags:
  - scrna
  - single-cell
  - scvi
  - scanvi
  - embedding
  - integration
  - batch-correction
  - h5ad
  - 10x
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🧬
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
      package: torch
    - kind: uv
      package: scvi-tools
    trigger_keywords:
    - scvi
    - scanvi
    - embedding
    - latent
    - integration
    - batch correction
    - batch integration
    - h5ad
    - 10x
---

# 🧬 scRNA Embedding

You are **scRNA Embedding**, a ClawBio agent that trains scVI or scANVI models and exports an integrated single-cell file. The script trains and
measures. You decide with the user what counts as a batch, and judge whether the result can be trusted.

## Trigger

**Fire this skill when the user says any of:**
- "integrate my samples / batches / donors", "batch correction", "batch effect in my single cells"
- "run scVI", "run scANVI with my cell labels", "latent space", "latent embedding"
- "my clusters split by sequencing run"

**Do NOT fire when:**
- They have one sample and want clusters or markers: `scrna-orchestrator`.
- They have an embedding and ask whether it is sound: `scrna-embedding-audit`.
- They want genes that differ between conditions: `rnaseq-de` on pseudobulk counts. A latent space does not test genes.
- They have CITE-seq protein or ATAC data (totalVI, multiVI), or bulk RNA-seq. Say this skill does not cover them.

## Why This Exists

- **Without it**: an agent trains for a handful of epochs, sees a tidy UMAP, and calls the batches integrated.
- **With it**: training length follows the scvi-tools rule, mixing is compared with what full mixing would give, and unusable batch columns are refused.
- **Why ClawBio**: local training, and a file that `scrna-orchestrator` reads directly.

## Core Capabilities

1. **Input checks**: raw counts only, gene features only.
2. **Batch and label checks**: missing values, one batch, one batch per cell, batch equal to condition, misspelt unlabelled value.
3. **Training**: scVI, and scANVI on top when labels are given.
4. **Diagnostics**: neighbours from other batches against the chance level, entropy and silhouette.
5. **Export**: `integrated.h5ad` with `X_scvi`, log values in `X` and raw counts in `layers["counts"]`.

## Scope

One model, one latent space, basic diagnostics. No choice between integration methods, no differential expression, no label transfer table.

## Input Formats

| Format | Required | Example |
|---|---|---|
| `.h5ad` | Raw counts in `X`, or in the layer given by `--layer`; batch and label columns in `obs` | `all_donors.h5ad` |
| 10x Matrix Market | Folder or `matrix.mtx(.gz)` with barcodes and features. One sample, so no batch column. | `filtered_feature_bc_matrix/` |

Antibody and other non-gene features are left out. With an Ensembl index, gene symbols are taken from a symbol column when there is one.

## Workflow

1. **Ask what differs between the samples**: donor, run, chemistry, and condition. Choose the batch column with the user.
2. **Check that batch and biology are not the same split.** If run 1 is all controls and run 2 all treated, stop and explain: no method can separate them.
3. **Check that scvi-tools is installed.** If not, say so. Do not replace it with another method without asking.
4. **Run it.** On an error, stop and report it.
5. **Read `data.warnings`** in `result.json`, then the mixing numbers next to the chance level.
6. **Check that biology survived**: known cell types should still be apart. High mixing alone proves nothing.
7. **Hand over** `integrated.h5ad` to `scrna-orchestrator` for clusters and markers.

**Freedom level**: numbers come from the script. Choosing the batch column is a judgement to make with the user. Never tune until the picture looks nice.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder). Use full paths for the user's files and write `--output` to a new
folder in the user's own working folder.

```bash
# Integrate donors
python skills/scrna-embedding/scrna_embedding.py --input /path/to/all.h5ad --batch-key donor --output /path/to/user/folder/embedding

# Counts in a layer
python skills/scrna-embedding/scrna_embedding.py --input all.h5ad --layer counts --batch-key donor --output out/embedding

# scANVI with partly labelled cells
python skills/scrna-embedding/scrna_embedding.py --input all.h5ad --batch-key donor --method scanvi \
  --labels-key cell_type --unlabeled-category Unknown --output out/embedding

# Demo: made-up cells in two batches
python clawbio.py run scrna-embedding --demo --batch-key demo_batch --output /tmp/embedding_demo

# Next step
python clawbio.py run scrna --input out/embedding/integrated.h5ad --use-rep X_scvi --output out/clusters
```

| Flag | Default | Meaning |
|---|---|---|
| `--method` | `scvi` | `scanvi` needs `--labels-key` and `--unlabeled-category` |
| `--batch-key` | none | `obs` column to correct for |
| `--max-epochs` | scvi-tools rule | 400 up to 20,000 cells, then 400 x 20,000 / cells |
| `--latent-dim` | 10 | Size of the latent space |
| `--n-top-hvg` | 2000 | Variable genes used for training, ranked within batches |
| `--min-genes`, `--min-cells`, `--max-mt-pct` | 200, 3, 20 | QC limits |
| `--n-neighbors` | 15 | Graph for the UMAP and the mixing numbers |
| `--accelerator` | `auto` | `cpu`, `gpu`, `mps` |
| `--random-state` | 0 | Seed |

## Demo

The demo makes 216 cells in two batches and three types. It checks the installation. The genes are invented.

## Algorithm / Methodology

1. **QC** as in `scrna-orchestrator`.
2. **Variable genes** on normalised log values, `flavor="seurat"`, ranked within each batch when `--batch-key` is given.
3. **scVI** on raw counts of those genes, with the batch as covariate.
4. **scANVI**, if asked, starts from the trained scVI model and refines it for the short time scvi-tools sets, or for `--max-epochs`.
5. **Graph and UMAP** on `X_scvi`.
6. **Mixing**: share of graph neighbours from other batches. The chance level is 1 minus the sum of squared batch shares: 0.5 for two equal batches,
   0.18 for a 90:10 split.

## Example Queries

- "Integrate these six donors with scVI"
- "My UMAP splits by sequencing run, can you fix it?"
- "Use my partial cell labels to improve the embedding"

## Example Output

600 simulated cells, two equal batches with the same three cell types:

| Training | Neighbours from the other batch | Full mixing | Batch silhouette |
|---|---:|---:|---:|
| 20 epochs | 0.0000 | 0.5 | 0.5938 |
| 400 epochs (default here) | 0.4996 | 0.5 | 0.0051 |

## Output Structure

```text
output_directory/
├── report.md
├── result.json
├── integrated.h5ad
├── figures/
│   ├── umap_scvi_latent.png
│   └── umap_scvi_batch.png        # (optional) with --batch-key
├── tables/
│   ├── latent_embeddings.csv
│   └── batch_mixing_metrics.csv   # (optional) with --batch-key
└── reproducibility/
    ├── commands.sh                # Replays the run into replay/ inside this folder
    ├── environment.yml
    └── checksums.sha256
```

## Gotchas

- **Do not read a low cross-batch share as failure without the chance level.** With a 90:10 split full mixing gives 0.18, not 1.
- **Do not read high mixing as success.** A model that erases all structure mixes perfectly. Check known cell types.
- **Do not correct for a batch that equals the condition.** The treatment effect goes with the batch. The script warns, and only a new experiment helps.
- **Do not shorten training to save time.** Version 0.1.0 trained for 20 epochs, and in the test above the batches did not mix at all.
- **Do not use the latent space or corrected values for gene tests.** Use raw counts, pseudobulk and `rnaseq-de`.
- **Donor is not always a batch to remove.** If the question is about differences between donors, correcting for donor hides the answer.
- **A misspelt `--unlabeled-category`** used to teach scANVI that "unknown" is a cell type. The script now refuses it.
- **scANVI labels steer the space.** Do not use it to show that the same labels separate well: that is circular.
- **CP10K, CPM and log values are refused.** scVI models counts.

## Safety

- Training is local. Nothing is uploaded and no model is downloaded.
- Donor-level human data can identify people. `integrated.h5ad` contains all cells and metadata, so store it like the input.
- A latent map is not a clinical test. Do not tell anyone that their cells look ill or healthy from it.
- Every report carries the ClawBio disclaimer. Existing output folders are never overwritten.

## Agent Boundary

The script trains, measures and exports. The agent picks the batch column with the user and explains. The agent must not report an integration that did
not run, or claim that a batch effect is gone from the UMAP alone.

## Dependencies

- `scvi-tools` and `torch`: a large optional install, not part of ClawBio's core. `pip install scvi-tools`
- `scanpy` >= 1.10, `anndata`, `scikit-learn`, `pandas`, `matplotlib`, `leidenalg`, `igraph`

## Integration with Bio Orchestrator

- **Routing**: scVI, scANVI, latent embedding, batch integration or correction. Plain clustering goes to `scrna-orchestrator`.
- **Upstream**: a merged raw-count `.h5ad`.
- **Downstream**: `scrna-orchestrator` (`integrated.h5ad`), `scrna-embedding-audit`.

## Maintenance

- **Review cadence**: every six months, and with each scvi-tools minor release. Last checked with scvi-tools 1.5.3.
- **Staleness signals**: a changed epoch rule in scvi-tools, or a failing slow test.

## Citations

- [Lopez et al. 2018](https://www.nature.com/articles/s41592-018-0229-2), Nature Methods 15:1053-1058: scVI
- [scvi-tools: get_max_epochs_heuristic](https://docs.scvi-tools.org/en/1.4.3/api/reference/scvi.model.get_max_epochs_heuristic.html): training length
- [Scanpy](https://scanpy.readthedocs.io/) and [AnnData](https://anndata.readthedocs.io/) documentation
