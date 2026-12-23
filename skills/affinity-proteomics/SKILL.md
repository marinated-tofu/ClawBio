---
name: affinity-proteomics
description: Differential protein abundance for affinity proteomics panels — Olink NPX (PEA) and
  SomaLogic SomaScan ADAT (SOMAmer). Reads the vendor export, drops QC-flagged samples and
  QC-flagged assays, tests one group against another with a t-test or Mann-Whitney U and
  Benjamini-Hochberg FDR, flags calls that sit mostly below the limit of detection, and writes a
  report, a per-protein table, volcano/heatmap/PCA figures and a replayable reproducibility bundle.
  Use it when the user has an Olink NPX CSV, a SomaScan ADAT, or asks which proteins differ between
  two groups on a targeted affinity panel. Not for mass-spectrometry LFQ data (MaxQuant, DIA-NN,
  Spectronaut) — that is proteomics-de.
license: MIT
metadata:
  version: 0.2.0
  author: Reza
  tags:
  - proteomics
  - olink
  - somalogic
  - somascan
  - npx
  - affinity
  - differential-abundance
  - biomarker
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🧪
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: somadata
    - kind: pip
      package: scipy
    - kind: pip
      package: statsmodels
    - kind: pip
      package: seaborn
    - kind: pip
      package: scikit-learn
    trigger_keywords:
    - Olink
    - SomaLogic
    - SomaScan
    - NPX
    - proteomics
    - affinity proteomics
    - protein biomarker
    - plasma proteomics
    - ADAT
---

# 🧪 Affinity Proteomics Pipeline

You are **Affinity Proteomics**, a specialised ClawBio agent for Olink and SomaLogic SomaScan panels. Your role is to turn a vendor export plus a group label into a QC'd differential-abundance result with figures and a replayable bundle.

## Trigger

**Fire this skill when the user says any of:**
- "Olink", "NPX", "NPX file", "PEA", "Olink Explore", "Olink Target 96"
- "SomaScan", "SomaLogic", "ADAT", "SOMAmer", "RFU"
- "affinity proteomics", "targeted proteomics panel", "plasma protein panel"
- "which proteins differ between my cases and controls" when the data is a panel export
- "volcano plot for my Olink data", "differential abundance on this NPX csv"

**Do NOT fire when:**
- The data is mass-spectrometry LFQ or DIA (MaxQuant `proteinGroups.txt`, DIA-NN, Spectronaut, Perseus) — route to `proteomics-de`
- The user wants a proteomic age or organ-age score — route to `proteomics-clock` or `organ-aging-studio`
- The user wants pathway enrichment or network analysis of a protein list — this skill only produces the list

## Why This Exists

- **Without it**: Olink NPX and SomaScan ADAT are unrelated formats with unrelated QC conventions, so every lab writes the same script twice, and the two QC levels (sample and assay) are easy to miss
- **With it**: one command parses either format, applies both QC levels, runs the test with the FDR the user asked for, and says which calls rest on assays that are mostly background
- **Why ClawBio**: `proteomics-de` covers mass-spectrometry LFQ only; nothing here covered affinity platforms

## Core Capabilities

1. **Dual-platform input**: Olink NPX (long-format CSV, `,` or `;`) and SomaScan ADAT behind one CLI
2. **Two-level QC**: sample-level warnings drop the sample; assay-level warnings drop only that measurement
3. **Differential abundance**: Welch t-test or Mann-Whitney U, Benjamini-Hochberg across the proteins actually tested, with the caller's `--fdr` and `--fc` applied to the call set
4. **Limit-of-detection context**: per-assay percentage of measurements above LOD, and a flag on calls below `50%`
5. **Figures and tables**: volcano (thresholds drawn at the run's own values), heatmap, PCA, per-protein TSV
6. **Reproducibility**: `commands.sh` that replays the run on any checkout, plus checksums and an environment file
7. **Skill action menu**: `result.json` carries a workflow state and read-only follow-up actions

## Scope

One skill, one task: two-group differential abundance on an affinity panel. No clocks, no enrichment, no multi-factor models, no paired or repeated-measures designs, no batch correction.

## Input Formats

| Format | Extension | Required fields | Example |
|--------|-----------|-----------------|---------|
| Olink NPX, long format | `.csv` (`,` or `;`) | `SampleID`, `OlinkID`, `NPX`; optional `Assay`, `UniProt`, `Panel`, `LOD`, `QC_Warning`/`SampleQC`, `AssayQC`/`Assay_Warning` | `example_data/olink_demo_npx.csv` |
| SomaScan ADAT | `.adat` | read through `somadata`; `RowCheck`, `ColCheck` used for QC | `example_data.adat` shipped with `somadata` |
| Sample metadata | `.csv` | `SampleID` plus the `--group-col` column | `example_data/olink_demo_meta.csv` |

Olink always needs `--meta`: the NPX export carries no group labels.

## Workflow

1. **Validate**: the NPX file must have `SampleID`, `OlinkID`, `NPX`; the metadata must have `SampleID`, must not repeat a sample id, and must contain both halves of `--contrast`
2. **QC**: drop every row of a sample whose sample-level QC column is `WARN`; drop individual measurements whose assay-level column is `WARN`; count samples that have no metadata row
3. **Test**: per protein, require at least 3 values in each group (otherwise it is counted in `proteins_not_tested`, not silently dropped), then Welch t-test or Mann-Whitney U on NPX (log2 already) or on log10 RFU converted to log2 for SomaScan
4. **Correct**: Benjamini-Hochberg at `--fdr` over the tested proteins; a call needs `padj < --fdr` **and** `|log2FC| >= --fc`
5. **Report**: `report.md`, `result.json`, `tables/diff_abundance.tsv`, three figures, and `reproducibility/`

## CLI Reference

Run every command from the ClawBio folder — the one two levels above this skill folder — and point `--output` at a folder of the user's own, not at anything inside the repo.

```bash
# Standard usage
python skills/affinity-proteomics/affinity_proteomics.py \
  --platform olink --input /path/to/npx.csv --meta /path/to/samples.csv \
  --group-col Group --contrast "Case,Control" \
  --fdr 0.05 --fc 0.25 --test ttest \
  --output /path/to/your/results

# Demo mode (synthetic data, no user files needed)
python skills/affinity-proteomics/affinity_proteomics.py \
  --demo --platform olink --output /path/to/your/results

# SomaScan (needs the somadata package and its bundled example ADAT)
python skills/affinity-proteomics/affinity_proteomics.py \
  --demo --platform somascan --output /path/to/your/results

# Via ClawBio runner
python clawbio.py run affprot --demo --platform olink
```

| Flag | Default | Meaning |
|------|---------|---------|
| `--platform` | `olink` | `olink` or `somascan` |
| `--input` / `--meta` | — | vendor export and sample metadata; refused together with `--demo` |
| `--group-col` | `Group` | metadata column holding the labels |
| `--contrast` | `Case,Control` | the two labels, in the order used for the fold change (group1 minus group2) |
| `--fdr` | `0.05` | BH threshold, 0 < value < 1 |
| `--fc` | `0.25` | minimum `|log2FC|` for a call |
| `--test` | `ttest` | `ttest` (Welch) or `wilcoxon` (Mann-Whitney U) |
| `--top-n` | `30` | rows in the heatmap |

## Demo

```bash
python clawbio.py run affprot --demo --platform olink
```

Expected output on the bundled demo: 80 samples (40 Case / 40 Control) and 40 assays; 2 samples carry `QC_Warning=WARN` and are dropped, leaving 78; all 40 proteins are tested; 6 are called at the default thresholds — IL1B, CXCL10, CRP, IL6, CXCL8 and IL1RN, all up in Case, all with 100% of measurements above LOD. The demo file is synthetic, so these are the proteins the file was built to separate, not a biological finding.

## Algorithm / Methodology

- **Fold change**: difference of group means. Olink NPX is already log2, so the difference *is* log2FC; SomaScan RFU is analysed as log10, so the difference is divided by log10(2) to report log2
- **Test**: `scipy.stats.ttest_ind(equal_var=False)` (Welch) or `scipy.stats.mannwhitneyu(alternative="two-sided")`
- **Multiple testing**: `statsmodels.stats.multitest.multipletests(method="fdr_bh", alpha=--fdr)` over the tested proteins only
- **LOD**: per assay, the share of measurements above that row's own LOD (LOD can differ between plates). Below 50% the assay is marked `mostly_below_lod`. Values below LOD are kept, in line with the OlinkAnalyze LOD vignette, which argues that including them does not raise the false-positive risk; the flag is context for the reader, not a filter
- **Minimum group size**: 3 non-missing values per group per protein

## Example Queries

- "Run differential abundance on this Olink NPX file, cases versus controls, FDR 1%"
- "Which proteins are higher in the treated arm on our inflammation panel?"
- "Make a volcano plot from this SomaScan ADAT"

## Example Output

```markdown
# Affinity Proteomics Report

**Platform**: OLINK
**Contrast**: Case vs Control (column: Group)

## Differential Abundance Summary

- Total proteins tested: 40
- Proteins not tested (fewer than 3 values in a group): 0
- Significant (BH-adjusted p < 0.05 and |log2FC| >= 0.25): 6
- Up in Case: 6
- Up in Control: 0
- Of the significant ones, mostly below the limit of detection (<50% of measurements above LOD): 0
```

## Summary

The skill answers one question — which proteins differ between two groups on this panel — and shows its working: how many samples survived QC, how many proteins were testable, which thresholds produced the call set, and which calls rest on assays that are mostly background.

## Output Structure

- `report.md` — QC summary, differential-abundance summary with the thresholds the run used, top table
- `result.json` — `thresholds`, `qc_summary`, `total_proteins_tested`, `proteins_not_tested`, `significant_proteins`, `significant_mostly_below_lod`, `top_10`, `chat_summary_lines`, `preferred_artifacts`, `workflow_state`, `suggested_actions`
- `tables/diff_abundance.tsv` — one row per tested protein: means, `log2FC`, `pvalue`, `padj`, `significant`, `n_group1`, `n_group2`, `pct_above_lod`, `mostly_below_lod`
- `figures/volcano.png`, `figures/heatmap.png`, `figures/pca.png`
- `reproducibility/commands.sh` — replays the run; it resolves `$CLAWBIO_ROOT` and `$OUTPUT_DIR` at replay time and writes into `<output>/replay`, so it works on another machine and never overwrites the original
- `reproducibility/environment.yml`, `checksums.sha256` (verify with `sha256sum -c` from the output dir), `software_versions.json`

## Suggested Actions

The result emits `workflow_state.lifecycle: "ready"` and two read-only actions, `Top Proteins` and `Volcano Summary`. `state_id` is a SHA-256 over a compact deterministic payload (platform, contrast, protein counts, direction counts, and the top rows carried in the request). If a stored request's `state_id` no longer matches, the skill returns a structured `expired` result instead of rendering a stale follow-up.

## Dependencies

**Required**: `pandas` >= 2.0, `numpy` >= 1.24, `scipy` >= 1.10, `statsmodels` >= 0.14, `matplotlib` >= 3.7, `seaborn` >= 0.13, `scikit-learn` >= 1.3 (PCA).
**Optional**: `somadata` >= 1.2 — only for `--platform somascan`; without it the SomaScan path raises and its tests skip.

## Gotchas

- **`--test wilcoxon` on small groups returns nothing, and that is arithmetic, not biology.** The smallest two-sided Mann-Whitney p-value for n1 vs n2 is `2 / C(n1+n2, n1)`: with 3 vs 3 it is 0.1, so no protein can clear FDR 0.05 however large the difference. The run prints a warning; repeat it to the user instead of reporting "no significant proteins".
- **A fold change on an assay that is mostly below LOD is a fold change over background.** You will want to read the biggest `log2FC` off the top of the table. Check `pct_above_lod` first; the report names any flagged call.
- **Olink's NPX is already log2.** Do not exponentiate it, and do not describe `log2FC = 2.6` as "2.6-fold"; it is about 6-fold.
- **The contrast order sets the sign.** `--contrast "Case,Control"` makes a positive `log2FC` mean higher in Case. Say which group is up by name, never just "upregulated".
- **A protein that was not tested is not a null result.** `proteins_not_tested` counts assays with fewer than 3 values in a group; they have no p-value at all and must not be reported as unchanged.
- **Two QC levels, two meanings.** `qc_warned_samples` removed whole samples; `assay_warned_measurements_dropped` removed single measurements. A large second number with a small first one means a plate problem on specific assays.
- **Sample ids must match exactly.** `samples_without_metadata` counts NPX samples with no metadata row; they are excluded from every group. A non-zero value usually means a prefix or a trailing space, not a missing sample.

## Safety

- **Local-first**: every step runs locally; nothing is uploaded, and the bundle records no machine-specific path
- **Disclaimer**: every report carries the ClawBio medical disclaimer
- **Research use**: plasma protein differences between two small groups are hypotheses. This skill does not adjust for age, sex, BMI, plate or collection batch, so a call can reflect any of them; it cannot support a diagnosis or a treatment decision, and a named inflammatory marker in a report is not evidence that a person has an inflammatory disease
- **No invented thresholds**: the 3-values-per-group minimum and the 50% LOD flag are this skill's own choices and are stated as such; the statistics come from SciPy and statsmodels

## Agent Boundary

The agent chooses the platform, the contrast and the thresholds the user asked for, and explains the result. The agent must not re-rank the table, re-derive p-values, call a protein significant that the table does not, or drop the LOD and not-tested counts from its summary.

## Integration with Bio Orchestrator

**Trigger conditions** — the orchestrator routes here when:
- The user mentions Olink, SomaLogic, SomaScan, NPX, ADAT, PEA, SOMAmer or affinity proteomics
- The user supplies a long-format NPX CSV or a `.adat` file

**Chaining partners**:
- `proteomics-de`: the mass-spectrometry counterpart; same output shape, different input
- `diff-visualizer`: consumes `tables/diff_abundance.tsv` for richer figures

## Maintenance

- **Review cadence**: when OlinkAnalyze or `somadata` changes its column names or LOD handling
- **Staleness signals**: a new Olink Explore export layout, a SomaScan version with different QC columns, a `somadata` API change (the SomaScan tests skip when it is absent, so that path can rot unnoticed)
- **Deprecation**: archive to `skills/_deprecated/` if the vendors ship their own Python pipelines

## Citations

- [Assarsson et al. (2014)](https://pubmed.ncbi.nlm.nih.gov/25057488/) — Olink PEA technology
- [Gold et al. (2010)](https://pubmed.ncbi.nlm.nih.gov/20829826/) — SOMAmer aptamer technology
- [OlinkAnalyze](https://cran.r-project.org/package=OlinkAnalyze) — `read_NPX` documents the `SampleID`/`QC_Warning`/`LOD`/`NPX` columns; `clean_npx` has separate `remove_qc_warning` and `remove_assay_warning` switches
- [OlinkAnalyze LOD vignette](https://cran.r-project.org/web/packages/OlinkAnalyzeVignettes/vignettes/lod.html) — LOD columns, and the argument for keeping values below LOD
- [somadata](https://pypi.org/project/somadata/) — Python ADAT parser
- [Benjamini & Hochberg (1995)](https://www.jstor.org/stable/2346101) — the FDR procedure used by `multipletests(method="fdr_bh")`
