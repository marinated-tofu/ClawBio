---
name: proteomics-de
description: >-
  Differential expression between two groups of label-free quantitative proteomics samples, from a
  MaxQuant `proteinGroups.txt` or a DIA-NN table: filter MaxQuant's reverse, contaminant and
  site-only hits, log2 transform, impute missing values from a down-shifted normal, run a pooled
  t-test per protein, and mark the proteins past Perseus's s0 significance curve, with the false
  discovery rate of that call set estimated by permuting the sample labels. Use when the user has
  LFQ intensities and a sample-to-group table and wants a volcano plot, a PCA, or a list of
  up- and down-regulated proteins. Not for raw mass-spectrometry files, peptide identification,
  pathway enrichment, TMT or SILAC ratios, or a design with covariates.
license: MIT
metadata:
  version: 0.2.0
  domain: proteomics
  tags:
  - proteomics
  - differential-expression
  - bioinformatics
  - quality-control
  inputs:
    - name: input_file
      type: file
      format: [txt, tsv, csv]
      description: MaxQuant proteinGroups.txt or a DIA-NN report with intensity columns
      required: true
    - name: metadata
      type: file
      format: [csv, tsv]
      description: "Sample table with two columns: sample_id and group"
      required: true
  outputs:
    - name: report
      type: file
      format: [md]
      description: Counts, what the s0 curve means, the permutation FDR, and the top proteins
    - name: result
      type: file
      format: [json]
      description: Parameters, counts, the permutation estimate and the top proteins
    - name: tables
      type: file
      format: [csv]
      description: de_results.csv, imputed_proteinGroups.csv and not_tested.csv
  dependencies:
    python: ">=3.10"
    packages:
      - pandas>=2.0
      - numpy>=1.24
      - scipy>=1.10
      - scikit-learn>=1.3
      - matplotlib>=3.7
      - seaborn>=0.12
  demo_data:
    - path: examples/test_proteinGroups.txt
      description: 2,383 yeast protein groups, 3 vs 3, from Keilhauer et al. 2015 (PMID 25363814)
  endpoints:
    cli: python skills/proteomics-de/proteomics_de.py --input {input_file} --metadata {metadata} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🥚
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    - win32
    install:
    - kind: pip
      package: pandas
    - kind: pip
      package: numpy
    - kind: pip
      package: matplotlib
    - kind: pip
      package: scikit-learn
    - kind: pip
      package: scipy
    - kind: pip
      package: seaborn
    trigger_keywords:
    - differential expression
    - proteinGroups
    - MaxQuant
    - DIA-NN
    - LFQ intensity
    - volcano plot
    - s0 curve
    - proteomics DE
---

# 🥚 Proteomics Differential Expression

## Trigger

Use this skill when the user has **protein-level LFQ intensities for two groups** and wants to know
which proteins differ: "run DE on this proteinGroups.txt", "which proteins go up in the treated
samples", "make me a volcano plot from this DIA-NN output".

Not this skill: raw `.raw`/`.d` files (that is a search engine's job), peptide or PTM level
analysis, pathway or GO enrichment, TMT and SILAC ratio designs, time courses, paired designs, and
anything with a covariate to adjust for.

## Why This Exists

The counts a DE run prints are easy to over-read. This skill reports what each number is: how many
proteins cleared a per-test boundary, how many of those rest on a group the imputer invented, how
many survive Benjamini-Hochberg, and what the permutation estimate of the false discovery rate of
the whole call set is. An earlier version labelled the s0 boundary "s0-based FDR correction",
counted everything past it as "significant proteins", and drew that boundary for a fixed 4 degrees
of freedom whatever the design was.

## Core Capabilities

- MaxQuant `proteinGroups.txt` and DIA-NN tables, with MaxQuant's own filter columns applied.
- Missing-value counts per group, taken before imputation, and a filter on them.
- Down-shifted normal imputation, vectorised and seeded.
- Pooled per-protein t-test with the design's own degrees of freedom.
- Perseus's s0 significance curve, plus Benjamini-Hochberg per protein.
- A permutation estimate of the false discovery rate of the call set.
- PCA, volcano and imputation figures; `report.md`, `result.json`, tables, RO-Crate and a
  replayable reproducibility bundle.

## Scope

**In scope**: two groups, at least two replicates each, protein-level intensities, one contrast per
run.

**Out of scope**: more than two groups at once, paired or blocked designs, covariates, peptide-level
statistics, normalisation beyond log2 (no VSN, no median centring, no LOESS), batch correction, and
any claim about biology.

## Input Formats

| Format | What is read |
|---|---|
| MaxQuant `proteinGroups.txt` | `Majority protein IDs`, every `LFQ intensity *` column; rows marked in `Reverse`, `Only identified by site` and `Potential contaminant` (or the older `Contaminant`) are dropped; `0` is read as missing |
| DIA-NN report (`.tsv`/`.txt`) | `Protein.Ids` and every column ending in `.raw` |

The metadata file is a `.csv` or `.tsv` with `sample_id` and `group`. Sample ids may carry a path
or a `.raw` suffix; both are stripped before matching, as is MaxQuant's `LFQ intensity ` prefix.
Every column of the matrix must appear in the metadata, or the run stops and names the missing
samples.

## Workflow

1. **Load and filter** the intensity matrix; read the metadata and align it to the columns.
2. **Count** the non-missing values per protein per group, before anything is imputed. A protein
   with fewer than `--min-valid` in *both* groups is written to `tables/not_tested.csv` instead.
3. **Log2 transform** and **impute** the rest from N(median − 1.8·sd, (0.3·sd)²).
4. **PCA** over the imputed matrix, for the sample-clustering figure.
5. **Test** each protein with a pooled t-test and compute Benjamini-Hochberg values.
6. **Call** the proteins past the s0 curve, then **estimate the FDR** of that set by relabelling.
7. **Write** the report, `result.json`, the tables, the figures and the bundle.

## CLI Reference

Run from the ClawBio folder, the one two levels above this skill folder:

```bash
# Bundled yeast dataset, 3 vs 3
python skills/proteomics-de/proteomics_de.py --demo --output ./de-demo

# MaxQuant, writing into a folder of yours
python skills/proteomics-de/proteomics_de.py \
  --input proteinGroups.txt --input-type maxquant \
  --metadata metadata.csv --contrast "treated,control" \
  --output ./de-run

# DIA-NN, a stricter missing-value filter and more permutations
python skills/proteomics-de/proteomics_de.py \
  --input report.tsv --input-type diann \
  --metadata metadata.csv --contrast "drug,dmso" \
  --min-valid 3 --permutations 1000 --output ./de-diann
```

| Flag | Default | Meaning |
|---|---|---|
| `--input` | — | The intensity table |
| `--input-type` | `maxquant` | `maxquant` or `diann` |
| `--metadata` | — | Sample table with `sample_id` and `group` |
| `--contrast` | `treated,control` | `treatment,control`; the two must differ |
| `--s0` | 0.1 | Perseus's fudge factor; larger means a larger fold change is needed |
| `--fdr` | 0.05 | The alpha the s0 curve is drawn at, and the BH cut-off |
| `--ttest-df` | from the design | Override the degrees of freedom. Passing one that contradicts the design prints a warning |
| `--imputation-shift` | 1.8 | Down-shift in standard deviations |
| `--imputation-scale` | 0.3 | Width of the imputed distribution, in standard deviations |
| `--min-valid` | 2 | Measured values needed in at least one group before a protein is tested |
| `--permutations` | 250 | Relabellings for the FDR estimate; 0 switches it off |
| `--seed` | 42 | Seed for imputation and permutations |
| `--output` | — | Output directory |
| `--demo` | off | The bundled dataset; cannot be combined with `--input` |

`--output` is your folder, and it must be empty or absent so a previous report is never
overwritten. `--demo` refuses `--input` and `--metadata` rather than ignoring them.

## Demo

`--demo` runs `examples/test_proteinGroups.txt`, 2,383 yeast protein groups over three `treated`
and three `control` samples, from Keilhauer et al. 2015 (PMID 25363814). With the defaults it
tests 2,032 proteins, leaves 37 untested for want of measured values, calls 214 past the curve, and
puts the false discovery rate of that set at about 2% from the nine distinct relabellings a 3-vs-3
design allows. 65 of the 214 rest on a group that was imputed.

## Algorithm / Methodology

**Filtering.** MaxQuant's `Reverse`, `Only identified by site` and contaminant marks are dropped,
`0` is read as missing, and a protein with no value anywhere is dropped.

**Missing values.** Counted per group first. Below `--min-valid` measured values in *both* groups a
protein is not tested at all: its fold change would be the difference between two invented
distributions. When one group clears the bar and the other does not, the protein is tested and
flagged `imputation_driven`, because that fold change is a measurement against the imputer.

**Imputation.** Every missing value is drawn from N(median − shift·sd, (width·sd)²) over the whole
matrix — the standard stand-in for "below the detection limit". It is an assumption: a value
missing for any other reason is replaced by a low number all the same.

**Test.** Pooled two-sample t-test per protein, df = n₁ + n₂ − 2. The earlier version ran Welch's
t-test, whose degrees of freedom differ per protein, and then judged its p-values against a curve
drawn at a fixed df from a flag.

**The s0 curve.** The SAM fudge factor (Tusher et al. 2001) as Perseus implements it: a protein is
called when −log₁₀p clears a boundary that rises as |log₂FC| falls, with an asymptote at
|log₂FC| = t_α·s0. **This is a per-test boundary, not a false discovery rate.**

**The false discovery rate.** Estimated by relabelling the samples and applying the same curve:
FDR ≈ median calls under relabelling / calls observed. With few replicates every distinct
relabelling is enumerated and the real grouping and its mirror are left out. Benjamini-Hochberg
values are reported per protein as well, in `padj` and `significant_bh`.

## Example Output

```markdown
- Proteins not tested (fewer than 2 measured values in both groups): 37
- Proteins past the s0 curve: 214
  - Upregulated: 66
  - Downregulated: 148
  - Of those, resting on an imputed group: 65
  - Of those, also significant after Benjamini-Hochberg at 0.05: 52
```

## Output Structure

```
output_directory/
├── report.md
├── result.json
├── figures/
│   ├── imputation_distribution.png
│   ├── pca.png
│   └── volcano.png
├── tables/
│   ├── de_results.csv            # every tested protein, with valid counts and both verdicts
│   ├── imputed_proteinGroups.csv
│   └── not_tested.csv            # only when some proteins were held back
├── ro-crate-metadata.json
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

Python 3.10+, `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`, `seaborn`. No network.

## Gotchas

- **"Past the s0 curve" is not "significant".** Quote the permutation estimate beside the count,
  and say how many of the calls rest on an imputed group.
- **A protein measured in one group only will look like the strongest hit.** Its fold change is a
  measurement against the imputer's distribution; it is flagged `imputation_driven` for that reason.
- **Imputation assumes missingness means low abundance.** A failed run, a wrong FASTA or a peptide
  that does not ionise all produce the same blank, and all are replaced by a low number.
- **Two or three replicates per group is very little.** df = 2 or 4 makes the t-test's variance
  estimate unstable, which is what s0 exists to soften; it does not make it reliable.
- **The volcano's y-axis is the raw p-value**, not the adjusted one. `padj` is in the table.
- **Changing `--s0` changes which proteins are called**, and so changes the permutation estimate
  too. Decide it before looking at the result, not after.
- **PCA is computed on the imputed matrix**, so a sample with many missing values is pulled toward
  the imputed distribution and can look like an outlier for that reason alone.
- **`--min-valid 2` is a floor, not a recommendation.** It is the smallest number of measured values
  at which a within-group variance exists at all. Published Perseus workflows usually filter harder,
  on a minimum number of valid values in at least one group; the Perseus paper does not state a
  default figure, so pick one for the experiment and raise `--min-valid` to it.

## Safety

Research use. These are group-level protein abundances, not a diagnosis, a biomarker or a clinical
result, and a protein on this list is a hypothesis for a follow-up experiment. Nothing is uploaded:
the run is entirely local.

## Agent Boundary

### This skill DOES:
- Filter, transform, impute and test protein-level LFQ intensities for one two-group contrast
- Report the call set with its permutation FDR, its BH values and its imputation-driven fraction
- Produce the figures, tables and a reproducible bundle

### This skill DOES NOT:
- Process raw mass-spectrometry files or identify peptides
- Perform pathway or functional enrichment
- Interpret the biology, or say what a protein's change means
- Control the false discovery rate by drawing the s0 curve at alpha; it estimates it instead

## Maintenance

Owner: ClawBio. `tests/test_proteomics_de_known_answers.py` pins the statistics against SciPy and
hand arithmetic; `test_demo_output_matches_snapshot` pins every demo number, so a change that moves
them shows up in the diff.

## Citations

- Keilhauer EC, Hein MY, Mann M. *Mol Cell Proteomics* 2015;14(1):120-35. PMID 25363814 — the
  source of `examples/test_proteinGroups.txt`.
- Tusher VG, Tibshirani R, Chu G. *PNAS* 2001;98(9):5116-21. PMID 11309499 — SAM, the s0 fudge
  factor and the permutation estimate of the false discovery rate.
- Tyanova S, Temu T, Sinitcyn P, et al. *Nat Methods* 2016;13(9):731-40. PMID 27348712 — Perseus,
  whose volcano-plot s0 curve this reproduces.
- Giai Gianetto Q, Couté Y, Bruley C, Burger T. *Proteomics* 2016;16(14):1955-60. PMID 27272648 —
  uses and misuses of the fudge factor; why s0 at a given alpha is not an FDR.
- Benjamini Y, Hochberg Y. *J R Stat Soc B* 1995;57(1):289-300 — the `padj` column.
- Michaelis AC, Brunner AD, Zwiebel M, et al. *Nature* 2023;624:192-200. PMID 37968396 — a recent
  application of the s0 curve in practice.
