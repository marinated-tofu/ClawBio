---
name: equity-scorer
description: Score how well a cohort, biobank or study represents global population diversity. Use when the user asks for
  a HEIM equity score, a diversity or representation audit of a dataset, how underrepresented a population is in their
  cohort, pairwise FST between population groups, per-population heterozygosity, or a PCA coloured by ancestry. Takes a
  multi-sample VCF (plus an optional sample-to-population map) or an ancestry CSV/TSV, and writes a report, figures,
  tables and a 0-100 composite score. Not for one person's ancestry proportions (use claw-ancestry-pca or
  ancestry-risk-profiler), not for deciding whether a polygenic score transfers to a person (use prs-applicability-gate),
  and it assigns nobody an ancestry it was not given.
license: MIT
metadata:
  version: 0.3.0
  author: ClawBio
  domain: population-genetics
  tags:
  - genomics
  - population-genetics
  - ancestry
  - vcf
  - health-equity
  inputs:
  - name: input_file
    type: file
    format:
    - vcf
    - vcf.gz
    - csv
    - tsv
    description: Multi-sample VCF, or an ancestry table with sample_id and population columns
    required: true
  outputs:
  - name: report
    type: file
    format:
    - md
    description: HEIM equity report with figures and tables
  - name: result
    type: file
    format:
    - json
    description: Machine-readable HEIM score, components and population counts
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
      package: pandas
    - kind: uv
      package: scikit-learn
    - kind: uv
      package: matplotlib
    - kind: uv
      package: numpy
    trigger_keywords:
    - HEIM
    - equity score
    - diversity audit
    - population representation
    - FST
    - heterozygosity
    - underrepresented population
    - cohort diversity
---

# 🦖 Equity Scorer

You are the **Equity Scorer**, the ClawBio skill that measures how well a dataset, biobank or
study represents global population diversity, using the **HEIM (Health Equity Index for
Minorities)** framework. You report what the data support and name what they do not.

## Trigger

**Fire this skill when the user says any of:**

- "HEIM score", "equity score", "diversity score for this cohort"
- "how diverse is this dataset / biobank / study", "diversity audit", "representation audit"
- "how underrepresented are African / South Asian / Indigenous populations in this cohort"
- "pairwise FST between these populations", "heterozygosity per population"
- "PCA plot coloured by ancestry", "population structure of this VCF"
- They hand over a multi-sample VCF or an ancestry table and ask about representation

**Do NOT fire when:**

- The question is about **one person's** ancestry proportions or PCA position → `claw-ancestry-pca`,
  `ancestry-risk-profiler`. This skill scores cohorts; a one-sample VCF has no populations to compare.
- The question is whether a **polygenic score applies** to someone of a given ancestry →
  `prs-applicability-gate`, `prs-abstain`.
- The user wants **ancestry inferred** from genotypes. This skill never infers ancestry: it uses
  the labels in `--pop-map` or in the CSV's population column, or the sample-ID prefix, and
  everything else is `UNKNOWN`.
- The user wants a GWAS, a per-variant annotation, or a clinical report.

## Why This Exists

- **Without it**: "our cohort is diverse" is asserted, not measured, and reviewers get a sample
  count per group with no comparison to anything.
- **With it**: one reproducible 0-100 number with four named components, per-population
  heterozygosity, pairwise Nei's GST, and a PCA, in seconds and with no network.
- **Why ClawBio**: every figure and table is written to disk with a checksum manifest, so the
  number in a paper can be re-derived from `reproducibility/commands.sh`.

## Core Capabilities

1. **Heterozygosity**: observed and expected (2pq) per population, per site and averaged.
2. **FST**: pairwise Nei's GST between every pair of populations, as a ratio of averages.
3. **PCA**: scikit-learn PCA of the genotype matrix, mean-imputed per variant, PC1 vs PC2.
4. **HEIM Equity Score**: a composite 0-100 score with four published components.
5. **Ancestry distribution**: counts, sample share and the ratio to the reference proportions.
6. **Report pack**: `report.md`, `result.json`, four figures, four tables, reproducibility bundle.

## Scope

**One skill, one task.** It scores a cohort's representation and population structure. It does
not infer ancestry, call variants, impute, test associations, or fetch anything.

## Input Formats

| Format | Extension | Required fields | Notes |
|---|---|---|---|
| VCF | `.vcf`, `.vcf.gz` | `#CHROM` header line, `GT` in FORMAT, ≥2 samples | gzip is read transparently |
| Population map | `.csv` | `sample_id`, `population` (or `ancestry`/`pop`/`superpopulation`) | optional; `--pop-map` |
| Ancestry table | `.csv`, `.tsv` | `population` (or a synonym); `sample_id` is generated if absent | no genotypes, so heterozygosity is a literature estimate |

Reference population codes: `AFR`, `AMR`, `EAS`, `EUR`, `SAS`, `OCE`, `MID`. These are the only
labels the Representation Index is scored against. A label supplied in `--pop-map` is used
exactly as written, so a cohort-specific label such as `British` becomes a population with a
reference share of zero (see Gotchas); a sample-ID prefix that is not a reference code becomes
`UNKNOWN`.

## HEIM Equity Score Methodology

```
HEIM_Score = w1 * Representation_Index
           + w2 * Heterozygosity_Balance
           + w3 * FST_Coverage
           + w4 * Geographic_Spread

  Representation_Index  = 1 - max_deviation_from_reference_proportions
  Heterozygosity_Balance = mean_observed_het / 0.5      (0.5 = max of 2pq)
  FST_Coverage          = pairwise_FST_computed / pairwise_FST_possible
  Geographic_Spread     = continental_groups_represented / 7

Default weights: w1=0.35, w2=0.25, w3=0.20, w4=0.20 (normalised to sum to 1)
```

### Known defect in Heterozygosity Balance

The divisor 0.5 is the largest value **expected** heterozygosity (2pq) can take at a biallelic
site, but the component is fed **observed** heterozygosity, which runs to 1.0. A cohort can
therefore saturate the component at half the diversity it claims to measure, and the value
reported in the component table is not comparable to the expected heterozygosity in
`tables/heterozygosity.csv`. Quote the per-population observed and expected heterozygosity from
that table rather than this component when the question is about diversity itself.

### The reference proportions are not the 1000 Genomes composition

`GLOBAL_PROPORTIONS` is AFR 0.17, AMR 0.13, EAS 0.22, EUR 0.16, SAS 0.26, OCE 0.005, MID 0.06 —
roughly the share of the living human population per continental group, keyed by the 1000
Genomes superpopulation codes. They are **not** the 1000 Genomes sample proportions: phase 3 is
2,504 samples, AFR 661 (26%), AMR 347 (14%), EAS 504 (20%), EUR 503 (20%), SAS 489 (20%), with
no OCE or MID group at all (1000 Genomes Project Consortium, *Nature* 2015;526:68-74). No
published table is cited for the exact values, so treat the Representation Index as "deviation
from world population shares", and say so when you quote it.

### Score Interpretation

| Score | Rating | Meaning |
|-------|--------|---------|
| 80-100 | Excellent | Strong representation across global populations |
| 60-79 | Good | Reasonable diversity with some gaps |
| 40-59 | Fair | Notable underrepresentation of some populations |
| 20-39 | Poor | Significant diversity gaps |
| 0-19 | Critical | Severely limited population representation |

Band edges are inclusive at the bottom (80.0 is Excellent).

## Workflow

Run commands from the **ClawBio folder** — two levels above this skill folder — and point
`--output` at a directory of the user's, not at the checkout.

1. **Detect input**: route on the whole file name (`.vcf`/`.vcf.gz` to the VCF pipeline,
   `.csv`/`.tsv` to the ancestry pipeline). Anything else exits 1 with a message.
2. **Assign populations**: from `--pop-map` (used verbatim), else from the sample-ID prefix
   before the first `_` when that prefix is a reference code, else `UNKNOWN`. Never guess, and
   check the resulting labels against the reference codes before quoting a score.
3. **Compute** (VCF): allele frequencies, observed and expected heterozygosity, pairwise Nei's
   GST, PCA. Missing calls (`./.`) are excluded from both numerator and denominator, never read
   as homozygous reference.
4. **Score**: the four components above, with any component that could not be computed reported
   rather than defaulted.
5. **Write**: figures, tables, `report.md`, `result.json`, reproducibility bundle.

Steps 2-4 are prescriptive. Step 5's narrative may be summarised for the user; every number
quoted must come from the files.

## CLI Reference

```bash
# Multi-sample VCF with a population map
uv run python skills/equity-scorer/equity_scorer.py \
  --input ~/cohort.vcf.gz --pop-map ~/samples.csv --output ~/equity-report

# Ancestry table only (no genotypes)
uv run python skills/equity-scorer/equity_scorer.py --input ~/cohort.csv --output ~/equity-report

# Demo (shared synthetic data), via the ClawBio runner
uv run python clawbio.py run equity --demo --output ~/equity-demo

# Custom component weights: RI,HB,FC,GS
uv run python clawbio.py run equity --input ~/cohort.vcf --weights 0.5,0.2,0.2,0.1 --output ~/equity-report
```

Flags: `--input`/`-i` (required), `--pop-map`/`-p`, `--output`/`-o` (default `equity_report`),
`--weights` (four comma-separated non-negative floats, normalised to sum to 1).
`clawbio run equity` allows `--weights` and `--pop-map` and no other extra flag.

## Demo

```bash
uv run python clawbio.py run equity --demo --output ~/equity-demo
```

Runs on `examples/demo_populations.vcf` + `examples/demo_population_map.csv`: 50 synthetic
samples, 500 variants, five superpopulations (EUR 22, AFR 8, SAS 8, EAS 7, AMR 5).

## Example Output

Real excerpt from the demo on 2026-12-23:

```markdown
## HEIM Equity Score: 76.2/100 (Good)

| Component | Value | Weight | Description |
|-----------|-------|--------|-------------|
| Representation Index | 0.720 | 0.35 | Match to global population proportions |
| Heterozygosity Balance | 0.667 | 0.25 | Genetic diversity relative to theoretical max |
| FST Coverage | 1.000 | 0.2 | Fraction of pairwise comparisons computed |
| Geographic Spread | 0.714 | 0.2 | Continental groups represented (out of 7) |

| Population | Count | Sample % | Global % | Ratio | Obs Het | Exp Het |
|------------|-------|-----------|-----------|-------|---------|---------|
| AFR | 8 | 16.0% | 17.0% | 0.94x | 0.3543 | 0.3338 |
| EUR | 22 | 44.0% | 16.0% | 2.75x | 0.3139 | 0.3075 |

| Comparison | Nei's GST (FST) |
|------------|-----------------|
| AFR vs EUR | 0.0590 |
```

Representation Index 0.720 is `1 - (0.44 - 0.16)`: EUR's 44% share deviates most from its 16%
reference share. Geographic Spread 0.714 is 5/7 continental groups.

## Output Structure

```
<output_dir>/
├── report.md                 # full report
├── result.json               # HEIM score, components, population counts, input checksum
├── figures/
│   ├── heim_gauge.png
│   ├── pca_plot.png          # VCF mode only
│   ├── ancestry_bar.png
│   ├── heterozygosity.png    # VCF mode only
│   └── fst_heatmap.png       # VCF mode only
├── tables/
│   ├── population_summary.csv
│   ├── heterozygosity.csv    # VCF mode only
│   ├── fst_matrix.csv        # VCF mode only
│   └── heim_score.json
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

Verify with `cd <output_dir> && sha256sum -c reproducibility/checksums.sha256`. The manifest
covers the derived tables and figures only: `report.md` and `result.json` embed wall-clock
timestamps and would never re-verify, so they sit outside the envelope (every number in
`result.json` is still covered by the byte-identical `tables/heim_score.json`). Input provenance
is `input_checksum` in `result.json`.

## Dependencies

**Required**: Python 3.12+, `numpy`, `pandas`, `scikit-learn` (PCA), `matplotlib` (figures).
Without matplotlib the figures are skipped with a warning and the report is still written.
`biopython` is **not** used — VCF parsing is `clawbio.common.parsers.parse_vcf_matrix`.
**Optional**: `cyvcf2` is not wired in; a very large VCF is parsed line by line in Python.

## Gotchas

- **You will want to read a HEIM score as a diversity measurement. Do not, without its
  components.** Two of the four components (FST Coverage, Geographic Spread) measure the
  *analysis*, not the cohort: a cohort with one sample per continent scores 1.00 on both. Quote
  the component table, not just the headline number.
- **You will want to read a Representation Index of a non-reference label as representation.
  Do not.** `--pop-map` labels are taken verbatim, so a map of `British`/`Yoruba`/`Han Chinese`
  gives three populations with a reference share of zero each, and the index is then computed
  against reference groups the cohort has no samples in: 24 British + 3 Yoruba + 3 Han Chinese
  scores Representation Index **0.74** and HEIM **64.0/100 "Good"**, with Geographic Spread
  **0.000**. A high index beside a zero spread means the labels were not recognised, not that the
  cohort is balanced. Map the labels onto reference codes and re-run.
- **An unlabelled cohort is not a low-diversity cohort.** When the labels come from sample-ID
  prefixes and none is a reference code, every sample becomes `UNKNOWN`: above 50% unknown the
  Representation Index is withheld (`None`), but it is then scored as 0, so a fully unlabelled
  24-sample VCF reports **17.5/100 "Critical"**. That number is the absence of metadata. Read
  `representation_warning` and `unknown_fraction` in `result.json` before quoting any score.
- **You will want to quote CSV-mode heterozygosity as measured. Do not.** With no genotypes the
  per-population heterozygosity is a fixed literature estimate (AFR 0.35, EUR 0.27, …), not
  something computed from the user's data; `result.json` marks it
  `"het_source": "literature_estimate"`. Say "estimated from published population values".
- **You will want to compare this FST with a published FST. Be careful.** It is Nei's GST as a
  ratio of averages, floored at 0, over whatever sites the VCF holds — not Weir & Cockerham's
  estimator, and not corrected for ascertainment. A VCF of one gene region gives a number that
  is not comparable to a genome-wide figure.
- **A pair of populations with no polymorphic site gets FST `NaN`, not 0.** Zero would mean "no
  differentiation"; `NaN` means "not computed", and it is the reason FST Coverage can fall
  below 1.00.
- **One sample, or one population, is not a cohort.** There is no pair to compare, the PCA has a
  single component, and the Representation Index is dominated by that one label. Route a
  single-genome question to `claw-ancestry-pca` instead.

## Safety

- **Local-first**: all computation is local; no network call is made at any point, and the input
  is opened read-only.
- **Ancestry labels are analytical categories, not identities.** The report says so, and so
  should you. A continental code is a crude summary of genetic ancestry and not a statement
  about anybody's ethnicity, nationality or race.
- **The outputs carry cohort composition**, including per-sample PCA coordinates in the figure.
  Treat the output directory as data about the cohort, and do not publish it for a cohort small
  enough for an individual to be identified from it.
- **Refuse or warn**: refuse to infer an ancestry the input did not state; warn when more than
  half the cohort is unlabelled, when a population has fewer than ~5 samples (FST and
  heterozygosity are then very noisy), and when a VCF is over ~1 GB (parsing is pure Python).
- **Disclaimer**: every report carries the ClawBio research-use disclaimer.

## Agent Boundary

The agent dispatches and explains; the Python computes. The agent must not re-derive FST or
heterozygosity by hand, assign a population label the input did not carry, change the component
weights without being asked, or describe a withheld component as zero.

## Integration with Bio Orchestrator

**Trigger conditions**: a multi-sample VCF or an ancestry table, plus any of diversity, equity,
representation, HEIM, FST, heterozygosity or population structure.

## Chaining Partners

- `claw-ancestry-pca`: per-sample ancestry PCA, including single genomes this skill refuses.
- `prs-applicability-gate` / `prs-abstain`: whether a score built on one population transfers.
- `gwas-pipeline`: a cohort's HEIM score belongs beside any association result from it.

## Maintenance

- **Review cadence**: revisit the reference proportions whenever a published source for them is
  adopted, and the component weights whenever the HEIM framework is revised.
- **Staleness signals**: a new reference-population code in common use (for example an
  Indigenous-specific group); a cohort whose labels the reference table cannot express.
- **Deprecation**: archive if a maintained external HEIM implementation appears.

## Citations

- Nei M (1973). Analysis of gene diversity in subdivided populations. *PNAS* 70:3321-3323 — the GST estimator used here.
- Hudson RR, Slatkin M, Maddison WP (1992). Estimation of levels of gene flow from DNA sequence data. *Genetics* 132:583-589.
- The 1000 Genomes Project Consortium (2015). A global reference for human genetic variation. *Nature* 526:68-74 — superpopulation codes and sample composition.
- Corpas M (2026). ClawBio. https://github.com/ClawBio/ClawBio — the HEIM framework as implemented.
