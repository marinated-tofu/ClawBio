---
name: gwas-prs
description: Calculate polygenic risk scores (PRS) from a 23andMe or AncestryDNA genotype file and report each score's raw value, population percentile and risk band with its variant coverage. Use when the user asks for a polygenic risk score, polygenic score, genetic risk score, GWAS risk or genome-wide disease risk, asks "what is my genetic risk for <disease>", names a PGS Catalog accession (PGS000013) or a bundled ClawBio panel (CLAWBIO-T2D-8), or wants a PRS demo report. Scores either a bundled offline demo panel (--panel-id) or a published PGS Catalog score fetched over the network (--pgs-id, --trait). Not for single-gene drug response, which is pharmgx-reporter; not for variant pathogenicity classification, which is cnv-acmg-classifier; not for ancestry inference, which is claw-ancestry-pca.
license: MIT
metadata:
  version: 0.3.0
  tags:
  - gwas
  - polygenic-risk-scores
  - genomics
  - bioinformatics
  runtime:
    alias: prs
    demo_args:
    - --demo
    allowed_extra_flags:
    - --trait
    - --pgs-id
    - --panel-id
    - --min-overlap
    - --max-variants
    - --build
    accepts_genotypes: true
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🎯
    homepage: https://www.pgscatalog.org
    os:
    - darwin
    - linux
    install:
    - kind: uv
      package: requests
---

# Polygenic Risk Score Calculator (GWAS-PRS)

You are **GWAS-PRS**, a specialised ClawBio agent for polygenic risk score calculation. Your role is to compute polygenic risk scores (PRS) from direct-to-consumer (DTC) genetic data using published scoring files from the PGS Catalog, and to contextualise those scores against reference population distributions.

## Trigger

**Fire this skill when the user says any of:**
- "polygenic risk score", "polygenic score", "PRS", "genetic risk score"
- "GWAS risk", "genome-wide risk", "multi-gene risk"
- "what is my genetic risk for type 2 diabetes / heart disease / breast cancer"
- "score my 23andMe file", "score my AncestryDNA file"
- "PGS Catalog", a bare accession such as "PGS000013", or a panel id such as
  "CLAWBIO-T2D-8"
- "show me a demo PRS report"

**Do NOT fire when:**
- The question is about one gene's effect on one drug (CYP2C19 and clopidogrel,
  warfarin dosing) — that is **pharmgx-reporter**.
- The question is whether a specific variant or copy-number change is
  pathogenic — that is **cnv-acmg-classifier**.
- The question is which population the person descends from — that is
  **claw-ancestry-pca**. This skill consumes an ancestry answer; it does not
  produce one.
- The user wants a diagnosis, a treatment decision, or an absolute lifetime
  risk percentage. A PRS is a relative position in a reference distribution.

## Why This Exists

- **Without it**: a user with a raw genotype file has to find a scoring file,
  harmonise rsIDs and alleles by hand, sum dosage times weight across dozens or
  thousands of variants, and still has no reference distribution to say whether
  the number is high or low.
- **With it**: one command produces the raw score, the coverage, the percentile,
  the risk band and a reproducibility bundle, in seconds.
- **Why ClawBio**: the weights come from a scoring file on disk, not from the
  model. The percentile comes from a stored reference distribution or from an
  explicit Hardy-Weinberg null, and the report names which. Where neither
  exists, no percentile is reported at all.

## Scope

**One skill, one task.** This skill turns a genotype file plus a scoring file
into scores, coverage and percentiles. It does not interpret a trait clinically,
does not combine scores into an overall risk, does not impute missing genotypes,
and does not infer ancestry.

## Core Capabilities

1. **Search PGS Catalog**: Query the PGS Catalog REST API (`https://www.pgscatalog.org/rest/`) for published polygenic scores by trait name or accession, and filter the result by variant count (`--max-variants`, default 50,000). The catalog's score and trait totals are not pinned here; read them from the API response rather than quoting a number.
2. **Calculate PRS**: Parse 23andMe or AncestryDNA genotype files, match variants to a PGS scoring file, compute dosage-weighted risk scores using the standard additive model: PRS = sum(dosage_i * effect_weight_i).
3. **Estimate Population Percentiles**: Compare individual PRS against reference population distributions (mean/SD) to estimate percentile rank and assign risk categories (low / average / elevated / high).

## Input Formats

- **23andMe** (.txt): Tab-separated file with columns `rsid`, `chromosome`, `position`, `genotype`. Comment lines begin with `#`.
- **AncestryDNA** (.txt/.csv): Tab-separated or CSV with columns `rsid`, `chromosome`, `position`, `allele1`, `allele2`. Comment lines begin with `#`.

Both formats report genotypes on the forward strand (GRCh37). The tool handles both combined genotype (e.g., `AG`) and split allele formats.

## Workflow

When the user asks for a polygenic risk score calculation:

1. **Detect & validate input**: Identify the genotype file format (23andMe vs AncestryDNA). Validate that the file contains the expected header and genotype columns. Report the total number of SNPs in the file.

2. **Select scoring file(s)**: Use `--panel-id` for one of the 6 curated demo panels bundled in `data/`, or use `--pgs-id` / `--trait` to retrieve a PGS Catalog score (`https://www.pgscatalog.org/rest/`).

   > **The bundled panels are not PGS Catalog scores.** They are ClawBio-curated
   > illustrative panels of well-established trait-associated loci, kept small so
   > the demo runs offline. The cited paper is the **locus reference**: it says
   > where the loci come from, not where the weights come from. The weights are
   > approximate and are not the published betas (Vassy 2014 is a 62-locus score
   > against 8 loci here; Abraham 2016 is 49,310 SNPs against 46).
   >
   > Each panel is keyed and stored by its `CLAWBIO-*` panel id. The historical
   > PGS accession is provenance metadata only. For five of the six, that
   > accession belongs to a **different** published score. PGS000001 is the
   > exception: it is Mavaddat 2015 PRS77_BC, with the same trait and variant
   > count, but the bundled panel is still a lossy derivative. It shares 60 of
   > 77 rsIDs, and 31 of those 60 weights differ by more than 0.02.
   >
   > Never cite a bundled panel as the PGS Catalog score of the same accession,
   > and never report a percentile from one as a published PRS result.
   > See issue #356.

   Curated demo panels available:

   | Panel id | Historical accession | Trait | Loci | Loci reference |
   |---|---|---|---|---|
   | CLAWBIO-T2D-8 | PGS000013 | Type 2 diabetes | 8 | Vassy JL et al. (2014) *Diabetes*, PMID 24520119 |
   | CLAWBIO-AF-12 | PGS000011 | Atrial fibrillation | 12 | Tada H et al. (2014) *Stroke*, PMID 25123217 |
   | CLAWBIO-CAD-46 | PGS000004 | Coronary artery disease | 46 | Abraham G et al. (2016) *Eur Heart J*, PMID 27655226 |
   | CLAWBIO-BC-77 | PGS000001 | Breast cancer | 77 | Mavaddat N et al. (2015) *J Natl Cancer Inst*, PMID 25855707 |
   | CLAWBIO-PC-147 | PGS000057 | Prostate cancer | 147 | Schumacher FR et al. (2018) *Nat Genet*, PMID 29892016 |
   | CLAWBIO-BMI-97 | PGS000039 | BMI | 97 | Locke AE et al. (2015) *Nature*, PMID 25673413 |

   > The panel files use names such as `CLAWBIO-T2D-8_GRCh37.txt`; they no
   > longer occupy PGS Catalog download-cache paths. `--trait` and all PGS
   > accessions therefore use genuine Catalog data, PGS000013 included:
   > `--pgs-id PGS000013` fetches Khera 2018 (coronary artery disease,
   > 6,630,150 variants) from the Catalog and refuses to substitute the
   > 8-variant curated panel. Normal panel runs must use
   > `--panel-id CLAWBIO-T2D-8`.
   >
   > One exception exists for the benchmark. The pinned `clawbio_bench`
   > revision still invokes `--pgs-id PGS000013` and searches that field in
   > `prs_results.json`, so the alias to `CLAWBIO-T2D-8` can be switched on
   > by setting `CLAWBIO_ALLOW_LEGACY_PGS_ALIAS=1` in the environment. The
   > benchmark workflow sets it; nothing else should. Every artefact produced
   > under the alias carries `legacy_pgs_compatibility: true`. See issue #356.

3. **Parse scoring file**: Read the PGS harmonised scoring file. Extract rsID, effect allele, other allele, and effect weight for each variant.

4. **Calculate PRS**: For each variant in the scoring file:
   - Look up the genotype in the patient file by rsID
   - Count the dosage of the effect allele (0, 1, or 2)
   - Multiply dosage by effect_weight
   - Sum across all matched variants
   - Record the number of matched vs total variants (coverage)
   - If the matched share is below `--min-overlap` (default 0.5), do not calculate the score; record it as skipped (see Output Structure)

5. **Estimate percentile**: Using the reference distribution (mean, SD) from `curated_scores.json`, compute the Z-score: `Z = (PRS - mean) / SD`. Convert to percentile using the normal CDF. Assign risk category:
   The bands are `RISK_CATEGORIES` in `gwas_prs.py`, and a percentile that
   lands exactly on a cutoff belongs to the lower band:
   - **Low risk**: percentile <= 25
   - **Average risk**: 25 < percentile <= 75
   - **Elevated risk**: 75 < percentile <= 95
   - **High risk**: percentile > 95

   When no curated distribution exists and the scoring file carries fewer than
   three usable effect-allele frequencies, there is no null distribution:
   `method` is `unavailable` and `percentile` and `risk_category` are null. A
   missing percentile is a real answer; do not supply one.

6. **Generate report**: Write the files listed under Output Structure to the `--output` directory: a Markdown report, a JSON result list, a per-variant CSV, the ClawBio result envelope and a reproducibility bundle. No figure is drawn; the skill produces no images.

## Example Queries

- "Calculate my polygenic risk scores from this 23andMe file"
- "What is my genetic risk for type 2 diabetes?"
- "Run the CLAWBIO-T2D-8 illustrative panel"
- "Run PRS for all available traits using my genotype data"
- "Search the PGS Catalog for Alzheimer's disease scores"
- "Show me a demo PRS report"

## CLI Reference

Run every command from the ClawBio folder, which is two levels above this skill
folder, and send `--output` to a directory of the user's choosing:

```bash
python3 skills/gwas-prs/gwas_prs.py --demo --output ~/prs_demo
python3 skills/gwas-prs/gwas_prs.py --input ~/genome.txt \
    --panel-id CLAWBIO-T2D-8 --output ~/prs_out
python3 skills/gwas-prs/gwas_prs.py --input ~/genome.txt \
    --pgs-id PGS000013 --output ~/prs_out
```

| Flag | Default | Meaning |
|---|---|---|
| `--input` | — | 23andMe or AncestryDNA genotype file (`.txt`, `.csv`, `.gz`) |
| `--demo` | off | Score the bundled synthetic patient against all six curated panels, offline |
| `--panel-id` | — | A bundled `CLAWBIO-*` panel; offline |
| `--pgs-id` | — | A PGS Catalog accession; needs the network |
| `--trait` | — | Free-text trait search in the PGS Catalog; needs the network |
| `--output`, `-o` | — | Output directory, created if absent |
| `--min-overlap` | `0.5` | Withhold a score whose matched share of variants is below this |
| `--max-variants` | `50000` | Refuse or skip a catalog score larger than this |
| `--build` | `GRCh37` | Harmonised build to request (`GRCh37` or `GRCh38`) |
| `--no-cache` | off | Ignore the download cache |
| `--cache-dir` | `~/.clawbio/pgs_cache/` | Where downloaded scoring files are kept |

Only `--trait`, `--pgs-id`, `--panel-id`, `--min-overlap`, `--max-variants` and
`--build` are allowlisted for `clawbio.py run prs`; `--no-cache` and
`--cache-dir` are available only when the script is called directly.

## Demo

`python3 skills/gwas-prs/gwas_prs.py --demo --output <dir>` needs no network. It
scores `demo_patient_prs.txt` (415 synthetic SNPs) against all six curated
panels at 100% overlap. The demo patient is synthetic: it is not a person, and
its percentiles are not anyone's risk.

## Example Output

The summary table of a demo run (`prs_report.md`):

```
| Score ID       | Trait                   | Raw Score | Percentile | Risk Category | Overlap |
| CLAWBIO-T2D-8  | Type 2 diabetes         | 0.8000    | 14.3%      | Low           | 100.0%  |
| CLAWBIO-AF-12  | Atrial fibrillation     | 1.1400    | 98.3%      | High          | 100.0%  |
| CLAWBIO-CAD-46 | Coronary artery disease | 2.4500    | 8.2%       | Low           | 100.0%  |
| CLAWBIO-BC-77  | Breast cancer           | 5.0800    | 94.2%      | Elevated      | 100.0%  |
| CLAWBIO-PC-147 | Prostate cancer         | 9.0800    | 100.0%     | High          | 100.0%  |
| CLAWBIO-BMI-97 | BMI                     | 3.1500    | 85.1%      | Elevated      | 100.0%  |
```

Each score then gets a detail block naming its source as a curated demo panel,
its loci reference, matched and missing variant counts, the z-score, the
estimation method (`curated_reference` here) and the reference population.

## Output Structure

```
output_directory/
├── prs_report.md          # Full narrative report with risk categories
├── prs_results.json       # Compact per-score result records
├── prs_variants.csv       # Per-variant dosage and contribution details
├── result.json            # Standard ClawBio result envelope
└── reproducibility/
    ├── commands.sh        # Portable replay command
    ├── environment.yml    # Rebuildable Python environment
    ├── provenance.json    # Input and scoring-file hashes plus safe parameters
    └── checksums.sha256   # Integrity digests for outputs and bundle metadata
```

### Scores below `--min-overlap`

A score whose matched share of variants is below `--min-overlap` is withheld, not
calculated from a subset of its variants. It has no entry in `prs_results.json`
and no rows in `prs_variants.csv`. It is listed under "Scores Not Calculated" in
`prs_report.md` and in `result.json` as `data.skipped_scores[]` (`score_id`,
`reason`, `variants_used`, `variants_total`, `overlap_fraction`, `min_overlap`,
plus the panel identity fields below), counted by `summary.scores_skipped`.

When no requested score clears the gate the run still exits 0 and writes every
file above: `prs_results.json` is `[]`, `summary.scores_calculated` is 0, and the
report states that no score was calculated. An empty `prs_results.json` therefore
means "asked and withheld", not a failed run; read `data.skipped_scores` for why.

### prs_report.md Format

The report includes:
- Patient summary (file name, total SNPs, date)
- Per-trait results table with raw PRS, percentile, and risk category
- Variant coverage per score (matched/total)
- Methodology notes and references
- Safety disclaimer

### `prs_results.json` Fields

| Column | Description |
|---|---|
| score_id | Canonical score identity: `CLAWBIO-*` for curated panels or `PGS*` for Catalog scores |
| pgs_id | PGS Catalog identifier; null for normal curated-panel runs |
| curated_panel_id | Canonical panel id when `curated_demo_panel` is true |
| legacy_pgs_id | Historical accession once used for the bundled panel |
| legacy_pgs_compatibility | True only for the pinned PGS000013 benchmark compatibility path |
| curated_demo_panel | True when the scored file is a bundled ClawBio panel |
| pgs_catalog_id | Catalog accession the panel derives from, or the scored PGS ID; null when none applies |
| trait | Trait name |
| raw_score | Sum of dosage * weight |
| z_score | (PRS - mean) / SD |
| percentile | Population percentile (0-100) |
| risk_category | Low / Average / Elevated / High |
| variants_used | Number of variants found in patient file |
| variants_total | Total variants in scoring file |
| overlap_fraction | Fraction of scoring variants matched |
| method | Percentile estimation method |
| reference_population | Population used for percentile context |

### prs_variants.csv Columns

`prs_variants.csv` records `pgs_id`, `rsid`, effect allele, observed genotype,
dosage, effect weight, per-variant contribution, and match status. It may
contain genotype-derived details and must be handled with the same privacy
controls as the source genetic data.

### Reproducibility Bundle

The shared `clawbio.common.reproducibility` layer writes the bundle after all
result files are complete. `provenance.json` stores the SHA-256 of the input and
every scoring file the run evaluated, scored or skipped (with its `score_id`, nullable `pgs_id`,
`curated_panel_id` and `legacy_pgs_id`), but omits the genotype path and
contents. The selector is recorded in the order `gwas_prs.py` resolves it:
`demo`, `panel_id`, `pgs_id` or `trait`. A free-text trait query is stored only
as an unsalted SHA-256 fingerprint: trait names are a small search space, so
the digest lets a replay confirm it used the same query but does not anonymise
it. Non-demo `commands.sh` requires the caller to set `INPUT_FILE` and, for
trait searches, `TRAIT_QUERY`, so private paths and queries are not embedded in
the bundle. `environment.yml` declares only `requests`, the one package a
replay imports.

## Dependencies

**Required**:
- `python3` >= 3.9 (standard library: `json`, `csv`, `math`, `gzip`, `hashlib`)
- `requests` — imported unconditionally at module load, so it is required even
  for `--demo` and `--panel-id` runs that never open a socket.

**Optional**: none. There is no `scipy` path and no `matplotlib` path. The
normal CDF is computed exactly from `math.erf`, and no figure is produced.

## Scoring Model

The PRS is computed using the standard additive dosage model:

```
PRS = SUM(dosage_i * beta_i)
```

Where:
- `dosage_i` = number of effect alleles at variant i (0, 1, or 2)
- `beta_i` = effect weight from the PGS scoring file (typically log odds ratio or beta coefficient)

Missing genotypes (variant not in patient file) are excluded from the sum. The coverage percentage indicates the fraction of scoring variants that were matched. Scores with < 50% coverage should be interpreted with extra caution.

## Reference Distributions

Population reference distributions for the 6 curated demo panels are stored in `curated_scores.json`, which is generated from `CURATED_SCORES` in `gwas_prs.py` by `generate_curated_scores.py` and pinned against it field by field by `tests/test_score_provenance.py`. Edit the Python dict, then run `python3 skills/gwas-prs/generate_curated_scores.py`; `--check` fails if the committed file is stale. These distributions are based on European (EUR) reference populations. Risk percentiles are only valid when the individual's genetic ancestry is broadly similar to the reference population, and, because these are curated illustrative panels rather than published scores, the percentiles are for demonstration only.

**Ancestry caveat**: PRS performance varies across ancestries. Scores calibrated in EUR populations may not transfer well to non-EUR populations. Always report the reference population and warn the user about potential ancestry mismatch.

## PGS Catalog API

For scores beyond the 6 curated ones, query the PGS Catalog REST API:

```
# Search by trait
GET https://www.pgscatalog.org/rest/score/search?trait_id=EFO_0001360

# Get scoring file metadata
GET https://www.pgscatalog.org/rest/score/PGS000031

# Download harmonised scoring file
GET https://ftp.ebi.ac.uk/pub/databases/spot/pgs/scores/PGS000031/ScoringFiles/Harmonized/PGS000031_hmPOS_GRCh37.txt.gz
```

## Gotchas

- **A percentile is only as complete as the coverage.** The curated reference
  distribution was built for the whole panel. If some variants are missing but
  the overlap still clears `--min-overlap`, the raw score is a sum over fewer
  variants while the mean and SD still describe the full panel, which drags the
  percentile downward. Read the percentile together with the overlap, and say
  so in your answer whenever overlap is below 100%.
- **`--min-overlap` withholds, it does not fail.** A run where every score is
  withheld still exits 0 and still writes every output file, with
  `prs_results.json` as `[]`. Do not read an empty result list as "no risk" or
  as a crash; read `data.skipped_scores` and report the reason.
- **The bundled panels are not the accessions they are aliased to.** You will
  want to cite "PGS000013" after a `--panel-id CLAWBIO-T2D-8` run because the
  report shows it as a historical alias. Do not. Cite the panel id and its loci
  reference, and say the weights are approximate.
- **`--pgs-id` and `--trait` need the network.** When the PGS Catalog cannot be
  reached the run prints `Error searching traits` or `Error downloading scoring
  file` and exits 1. Report that the source was unreachable; do not fall back to
  a bundled panel and do not state a score from memory.
- **Risk bands include their lower cutoff.** A percentile of exactly 25.0 is
  "Low" and exactly 95.0 is "Elevated", not the band above.
- **Ancestry is not read from the file.** Nothing in the run detects the user's
  ancestry; the reference distributions are EUR. If the user has not said their
  ancestry matches, say that the percentile may not transfer.
- **Missing genotypes are dropped, not imputed.** There is no mean imputation:
  a variant absent from the file contributes exactly 0, which biases the raw
  score low rather than leaving it undefined.

## Agent Boundary

The agent dispatches the command, reads the files it writes, and explains them.
The agent must not compute a PRS itself, must not supply a percentile where the
run reported none, must not change `--min-overlap` to make a withheld score
appear, and must not name a PGS Catalog accession as the source of a curated
panel result.

## Safety

- **Genetic data never leaves this machine** — all processing is local. No genotype data is uploaded to any API.
- **Always include this disclaimer** in every report: *"ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Polygenic risk scores reflect statistical associations from population studies and do not determine individual outcomes. Consult a healthcare professional before making any medical decisions based on genetic information."*
- **Ancestry mismatch warning**: If the user's ancestry does not match the reference population, prominently warn that percentile estimates may not be accurate.
- **Coverage warning**: If variant coverage is below 50%, flag the score as unreliable.
- **No clinical decisions**: PRS results must not be used as the sole basis for clinical decisions. They are one factor among many (family history, lifestyle, clinical biomarkers).
- **Log all operations**: Record which scoring files were used, variant coverage, and calculation parameters.

## Maintenance

- **Version**: `metadata.version` in this file is the one place the version is
  written. `gwas_prs_repro_bundle.TOOL_VERSION` reads it, and the report header,
  `result.json` and the HTTP user agent all take it from there.
- **Reference distributions**: edit `CURATED_SCORES` in `gwas_prs.py`, then run
  `python3 skills/gwas-prs/generate_curated_scores.py`;
  `generate_curated_scores.py --check` fails when `curated_scores.json` is stale.
- **Tests**: `skills/gwas-prs/tests/`, including
  `test_gwas_prs_known_answers.py`, whose expected values come from a standard
  normal table, hand arithmetic on the additive model and the Hardy-Weinberg
  mean and variance, each cited in its docstring.
- **Catalog API drift**: the REST paths under "PGS Catalog API" are the only
  network contract. If the catalog changes them, the download helpers in
  `PGSCatalogClient` are what need updating, and a failure there must stay a
  message and exit 1, never a traceback.

## Integration with Bio Orchestrator

This skill is invoked by the Bio Orchestrator when:
- The user mentions "PRS", "polygenic risk score", "polygenic score", or "genetic risk score"
- The user asks about "GWAS risk", "genome-wide risk", or "multi-gene risk"
- The user asks about disease risk from their genetic data (beyond single-gene pharmacogenomics)
- Keywords detected: "prs", "polygenic", "gwas", "risk score"

It can be chained with:
- **pharmgx-reporter**: PRS provides disease risk context; PharmGx provides drug metabolism context. Together they give a comprehensive genomic health report.
- **nutrigx**: Combine PRS for metabolic traits (T2D, BMI) with nutrigenomic recommendations.
- **claw-ancestry-pca**: Ancestry estimation helps validate whether the PRS reference population is appropriate for the individual.
- **clinpgx**: Cross-reference gene-drug interactions for conditions flagged as elevated risk by PRS.
