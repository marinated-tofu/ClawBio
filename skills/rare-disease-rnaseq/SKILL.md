---
name: rare-disease-rnaseq
description: >-
  Find expression outliers in blood RNA-seq for rare-disease diagnostics: score each case
  sample's genes against a control reference panel with a robust (median/MAD) z-score and
  rank the outliers that fall in a dosage-sensitive disease-gene panel. Use it when a user
  asks to find expression outliers, screen a WGS-negative or VUS patient's RNA-seq for a
  candidate diagnosis, run an OUTRIDER/DROP-style aberrant-expression screen, or build a
  control reference for outlier calling. It is NOT differential expression between groups
  (use rnaseq-de) and NOT splicing-outlier or FRASER-style analysis; it refuses to call
  outliers from a control panel too small to support a MAD.
license: MIT
metadata:
  openclaw:
    requires:
      bins:
      - python3
      env: null
      config: null
    always: false
    emoji: 🩸
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: uv
      package: pandas
      bins: null
    - kind: uv
      package: numpy
      bins: null
    - kind: uv
      package: matplotlib
      bins: null
  tags:
  - rna-seq
  - rare-disease
  - outlier-detection
  - OUTRIDER
  - FRASER
  - diagnostic
  - blood
  - transcriptomics
  - haploinsufficiency
  trigger_keywords:
  - rare disease rnaseq
  - expression outlier
  - aberrant expression
  - OUTRIDER
  - blood rna-seq diagnostic
  - undiagnosed
  - candidate diagnosis
  version: 0.2.0
---

# 🩸 Rare-Disease Blood RNA-seq Outlier Detection

Scores each case sample's per-gene expression against a control reference panel and flags
candidates in a curated dosage-sensitive disease-gene panel. It reproduces the diagnostic
*principle* of aberrant-expression screening (one case against many controls, filtered by
a disease panel) with a robust median/MAD statistic instead of OUTRIDER's autoencoder.

## Trigger

**Fire this skill when the user says any of:**
- "expression outlier", "aberrant expression", "outlier gene in this patient"
- "RNA-seq for an undiagnosed patient", "WGS-negative, what does the RNA say"
- "OUTRIDER", "DROP pipeline", "aberrant expression screen"
- "score my cases against a control panel"
- "candidate diagnosis from blood RNA-seq"

**Do NOT fire when:**
- The user wants differential expression between two groups or conditions → `rnaseq-de`.
- The user wants splicing outliers / aberrant splicing (FRASER, FRASER2). This skill does
  **not** do splicing; say so and point at the DROP pipeline.
- The user wants mono-allelic expression or allele-specific expression.
- The user has no control panel at all: outlier calling is defined against controls, and
  the skill refuses rather than invent a reference.

## Why This Exists

- **Without it**: an agent handed a counts matrix will "see" a low gene and call it a
  diagnosis, with no reference distribution, no panel filter and no record of how many
  genes it could not score.
- **With it**: one reproducible statistic per case-gene cell, an explicit list of genes
  that *could not* be screened, a refusal when the control panel cannot support a MAD, and
  a disease-panel filter with the mechanism and phenotype for each hit.
- **Why ClawBio**: the panel, the statistic and the refusal thresholds are in the repo and
  cited; nothing is inferred from gene names.

## Core Capabilities

1. **Robust per-gene scoring**: library-size normalisation (CPM), log2, then
   `0.6745 (x - median) / MAD` computed on the controls only.
2. **Disease-panel prioritisation**: hits in `data/disease_panel.csv` (50 haploinsufficient
   genes with mechanism and phenotype) are separated from off-panel hits.
3. **Honest gaps**: zero-MAD genes, missing case cells and missing control cells are
   counted, named in the report and written to `result.json`.
4. **Refusals**: a control panel below the floor, a sample listed as both case and control,
   duplicate gene rows, non-numeric or negative counts all stop the run.

## Scope

**One skill, one task**: aberrant *expression* outliers for case samples against a control
panel. No splicing, no differential expression, no variant interpretation.

## Input Contract

| Input | Flag | Format |
|---|---|---|
| Counts matrix | `--counts` | `.csv`/`.tsv`, rows = genes (HGNC symbol, unique), columns = sample IDs, values = raw non-negative counts |
| Cases | `--cases` | `.txt`, one case sample ID per line |
| Controls | `--controls` | `.txt`, one control sample ID per line, **n ≥ 50 recommended, n ≥ 10 required** |
| Disease panel (optional) | `--panel` | `.csv` with `gene`, `mechanism`, `phenotype`; defaults to the bundled 50-gene panel |

A gene symbol must appear once. `NA` and empty cells are read as missing and counted; a
non-numeric string (for example `not_a_count`) or a negative value stops the run.

This skill predates the `--input` convention and takes three separate input flags; there is
no `--input`. Everything else (`--output`, `--demo`) follows the standard contract.

## Workflow

1. **Validate**: duplicate genes, case/control overlap, unknown sample IDs, non-numeric or
   negative counts, control-panel size. Any problem exits 3 with the reason on stderr.
2. **Normalise**: CPM per sample, then log2(CPM + 1).
3. **Reference**: per-gene median and MAD across the **controls only**.
4. **Score**: modified z per case-gene cell; `None` (not a number) where the statistic is
   undefined, so an unscorable cell can never pass a threshold.
5. **Call and rank**: |z| ≥ threshold, panel hits first, then by |z| descending.
6. **Report**: `report.md`, `result.json`, `tables/`, `figures/`, `reproducibility/`.

Steps 1-4 are prescriptive; the narrative in step 6 may be reworded, but the refusal and
"not screened" statements may not be dropped.

## CLI Reference

Commands run from the **ClawBio folder** (two levels above this skill folder; when the
skill is installed as a plugin that folder is not the agent's working directory, so `cd`
there first). Write `--output` to a directory of the user's, not into the skill folder.

```bash
# Standard usage
python skills/rare-disease-rnaseq/rare_disease_rnaseq.py \
  --counts counts.csv --cases cases.txt --controls controls.txt \
  --output <report_dir>

# A stricter or looser call threshold
python skills/rare-disease-rnaseq/rare_disease_rnaseq.py ... --z-threshold 5

# Demo mode (synthetic data, no user files needed)
python skills/rare-disease-rnaseq/rare_disease_rnaseq.py --demo --output /tmp/rd_demo

# Via the ClawBio runner (alias rdoutlier)
python clawbio.py run rdoutlier --demo
```

Exit codes: `0` success, `2` missing required inputs, `3` the input cannot be analysed
(reason on stderr).

`--allow-small-panel` forces a run with fewer than 10 controls and labels every z-score as
not interpretable. It is only available on the direct script invocation: the runner's
`allowed_extra_flags` for `rdoutlier` in `clawbio/cli.py` does not list it.

## Demo

```bash
python clawbio.py run rdoutlier --demo
```

100 synthetic controls + 2 cases over 200 genes (50 panel + 150 background), with FBN1
collapsed to ~10% in CASE-001 and NF1 raised 4x in CASE-002. With seed 42 the run calls 5
outlier events, 3 of them in the panel, and recovers FBN1 (z ≈ -18.6, down) and NF1 (up).
The demo data is written to `demo_data/` inside the output directory and is clearly
synthetic (sample IDs `CTRL-000`…, `CASE-001`).

## Algorithm / Methodology

1. CPM: `1e6 * count / library size` per sample (edgeR/limma definition, McCarthy et al.
   2012, NAR 40:4288-4297), then `log2(CPM + 1)`.
2. Per gene, across controls only: `median`, and `MAD = median(|x - median|)`.
3. Modified z-score `M = 0.6745 (x - median) / MAD` (Iglewicz & Hoaglin, *How to Detect
   and Handle Outliers*, ASQC Basic References in Quality Control Vol. 16, 1993).
4. Call when `|M| ≥ --z-threshold` (default 3.0). `down` means below the control median -
   the direction consistent with haploinsufficiency; `up` is reported but is not a
   haploinsufficiency signal.
5. Panel membership from `data/disease_panel.csv`; panel hits rank above off-panel hits.

**Key parameters**

| Parameter | Value | Source |
|---|---|---|
| Modified-z constant | 0.6745 | Iglewicz & Hoaglin 1993 |
| Default call threshold | \|z\| ≥ 3.0 | Convention for the modified z-score; tune per cohort, it is not a calibrated FDR |
| Recommended controls | 50 | This skill's documented input contract |
| Required controls | 10 | ClawBio refusal floor (not a published threshold): below it the MAD is a jitter estimate and z inflates - measured, 3 controls with identical TP53 counts scored z = -21.5 |

**What this is not**: there is no autoencoder, no negative-binomial model, no p-value, no
multiple-testing correction and no confounder (RIN, batch, hidden factor) correction. A
|z| here is not an OUTRIDER p-value and must not be reported as significance.

## Example Queries

- "Score these two cases against my 80-sample control panel and show panel hits."
- "My patient is WGS-negative; is anything aberrantly expressed in their blood RNA?"
- "Which genes could you not screen in this matrix?"

## Example Output

```markdown
# Rare-Disease Blood RNA-seq Outlier Report

## Cohort summary

- Cases analysed: **2**
- Control reference panel: **100** samples
- Genes screened: **200**
- Outlier threshold: **|z| >= 3.0**
- Outlier events called: **5**
- Genes that could not be scored (zero MAD): **0**
- Case gene cells not assessed (missing values): **0**

### CASE-001

**Disease-panel outliers (clinical priority):**

| Gene | Direction | z-score | Mechanism | Associated phenotype |
|------|-----------|---------|-----------|----------------------|
| FBN1 | down | -18.62 | haploinsufficiency | Marfan syndrome |

**Suggested next step:** correlate flagged outlier(s) with phenotype, review WGS variant
calls in the same gene, present at MDT.
```

## How to Read the Results

| Field | Meaning | What it is not |
|---|---|---|
| `z_score` | robust standard deviations from the control median | not a p-value, not corrected for anything |
| `direction: down` | below the control median | consistent with haploinsufficiency, not proof of it |
| `in_panel` | the gene is in the disease panel | not a diagnosis; the panel carries no inheritance or penetrance model |
| `genes_excluded_zero_mad` | genes with no variation in the controls, so no z exists | **not screened** - absence from the table says nothing |
| `gene_case_cells_not_assessed` | missing or non-finite case values | not normal expression |
| `control_panel_sufficient: false` | fewer than 50 controls | the z-scores are not interpretable as evidence |
| `status: warning` | the run completed with a small panel | not a clean result |

Blood RNA-seq only sees genes expressed in blood. A gene absent from the matrix, or with
near-zero counts throughout, was never testable in this tissue; that is not evidence of
normal dosage.

## Output Structure

```
output_directory/
├── report.md                     # per-case candidate outliers + unscreened genes
├── result.json                   # standard ClawBio envelope
├── figures/
│   └── case_outlier_heatmap.png  # z-scores across cases x top genes (placeholder when no calls)
├── tables/
│   ├── outlier_calls.csv         # all flagged outliers with z-score, direction, mechanism
│   └── per_gene_stats.csv        # control median + MAD per gene
├── demo_data/                    # --demo only: the synthetic counts, cases and controls
└── reproducibility/
    ├── commands.sh               # replays the run into this directory
    ├── environment.yml
    ├── inputs.json               # SHA-256 of the panel and, for real runs, each input file
    └── checksums.sha256          # every output, relative to this directory
```

## Dependencies

**Required**: `pandas`, `numpy`, `matplotlib` (headless Agg backend).
**Optional**: none.

## Gotchas

- **A small control panel manufactures outliers.** With 3-5 controls the MAD is a jitter
  estimate: a gene whose counts are *identical* in every sample scored z = -21.5 and was
  reported as a haploinsufficiency candidate (TP53, measured on 50/50/50 controls). The
  skill now refuses below 10 controls and labels 10-49 as not interpretable. Do not work
  around this by lowering `--z-threshold`.
- **Zero-MAD genes are not "normal", they are unscreened.** They have no z at all. Read
  `genes_excluded_zero_mad` before concluding a panel gene is unremarkable.
- **A missing value is not a reference value.** A NaN z fails every threshold comparison,
  so before v0.2.0 a case gene with a blank cell vanished from the output entirely. It is
  now counted as not assessed.
- **A case listed among the controls hides itself.** Its own value shifts the median it is
  scored against; with a small panel it can shift it enough to drop below threshold. The
  run refuses this input rather than warning about it.
- **Up-outliers are not haploinsufficiency.** The panel's mechanism column says
  "haploinsufficiency" for every gene; an *up* outlier in such a gene does not support that
  mechanism, and the report's mechanism column is panel metadata, not an interpretation of
  the direction.
- **|z| is not significance.** There is no p-value and no multiple-testing correction, so
  with thousands of genes some |z| ≥ 3 cells are expected by chance. Use the panel filter
  and the phenotype, not the count of events.
- **CPM couples genes.** With a handful of genes in the matrix, one gene's change moves
  every other gene's CPM. Score against a full expression matrix, not a gene subset.
- **The demo's numbers move with the seed.** `--seed` changes every z; the snapshot test
  pins seed 42.

## When to Refuse or Warn

| Situation | Behaviour |
|---|---|
| Fewer than 10 controls | exit 3; no tables written. `--allow-small-panel` forces the run and labels every z not interpretable |
| 10-49 controls | runs, `status: warning`, `control_panel_sufficient: false`, banner in the report |
| A sample in both the case and control list | exit 3 |
| Duplicate gene rows | exit 3, naming the duplicated symbols |
| Non-numeric or negative counts | exit 3 |
| Sample IDs not in the matrix | exit 3 |
| User asks for a diagnosis, a p-value, splicing outliers, or interpretation of an up-outlier as haploinsufficiency | refuse the claim; report what the statistic supports and name the DROP/OUTRIDER/FRASER2 path |

## Safety

- **Local-first**: no network calls; the panel is a bundled file. Compatible with secure
  research environments (Genomics England RE pattern).
- **Disclaimer**: every report carries the ClawBio medical disclaimer.
- **No hallucinated science**: the statistic, its constant and the panel rows are cited;
  the control floors are labelled as ClawBio refusal guards, not published thresholds.
- **Patient-safety specifics**: a panel-gene outlier is a *candidate* for MDT review
  alongside the phenotype and the WGS calls - never a diagnosis, and never a reason to stop
  looking at the other genes, many of which this method cannot screen at all.

## Agent Boundary

The agent dispatches and explains. The agent must not: convert a z-score into a p-value or
a diagnosis, lower the threshold or force a small panel to produce hits, or describe a gene
absent from the outlier table as normal.

## Integration with Bio Orchestrator

**Routes here when**: the request mentions expression outliers, aberrant expression,
OUTRIDER/DROP, or a counts matrix with case and control sample lists.

**Chaining partners**:
- `rnaseq-de`: group comparisons, the other side of the same counts matrix.
- `clinical-variant-prioritizer`: an outlier gene is a filter for the patient's variants.
- `profile-report`: panel hits feed a unified profile.

## Maintenance

- **Review cadence**: with each disease-panel update (ClinGen dosage sensitivity, PanelApp).
- **Staleness signals**: a new panel release; a published calibration that would let this
  skill report significance rather than a raw |z|.
- **Deprecation**: supersede with a DROP/OUTRIDER wrapper if ClawBio gains an R stack; the
  I/O contract is designed to make that a drop-in swap.

## Production Path

| Component | This skill | Production |
|---|---|---|
| Aligner + quantifier | none (counts in) | STAR + featureCounts, or Salmon |
| Outlier algorithm | robust per-gene modified z | OUTRIDER autoencoder (NB model, p-values) |
| Splicing | none | FRASER2 |
| Control panel | user-supplied, n ≥ 50 | large ancestry-matched biobank panel |
| Confounder correction | none | DROP (RIN, batch, hidden factors) |
| Disease panel | 50 haploinsufficient genes | ClinGen dosage sensitivity + PanelApp |

## Citations

- Iglewicz B, Hoaglin DC. *How to Detect and Handle Outliers.* ASQC Basic References in
  Quality Control, Vol. 16, 1993; the modified z-score and its 0.6745 constant.
- McCarthy DJ, Chen Y, Smyth GK. *Differential expression analysis of multifactor RNA-Seq
  experiments with respect to biological variation.* Nucleic Acids Res 2012;40:4288-4297;
  the CPM definition.
- Brechtmann F, Mertes C, Matusevičiūtė A, et al. *OUTRIDER: A Statistical Method for
  Detecting Aberrantly Expressed Genes in RNA Sequencing Data.* Am J Hum Genet
  2018;103(6):907-917, doi:10.1016/j.ajhg.2018.10.025; the autoencoder method this skill
  approximates and defers to.
- [gagneurlab/drop](https://github.com/gagneurlab/drop); the production pipeline
  (OUTRIDER + FRASER2 + confounder correction).
- `data/disease_panel.csv`; the bundled dosage-sensitive gene panel used for prioritisation.
