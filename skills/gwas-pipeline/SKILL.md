---
name: gwas-pipeline
description: >-
  Runs a genome-wide association study from PLINK or BGEN genotypes (PLINK2 quality control, then REGENIE step 1 and step 2),
  or summarises a finished REGENIE step 2 file, giving Manhattan and QQ plots, lambda GC, lead variants per locus and a
  report. Use when the user has genotypes and a phenotype and wants an association test, says GWAS, case-control analysis,
  REGENIE or PLINK2, or has a .regenie file and wants plots, loci, inflation or the top hits. Not for looking up one variant
  (gwas-lookup), reformatting or merging summary statistics from other tools (gwas-sumstats-harmonize), credible sets
  (fine-mapping), polygenic scores (gwas-prs), ancestry PCs (claw-ancestry-pca) or testing causality (mendelian-randomisation).
license: MIT
metadata:
  version: 0.2.0
  author: Reza
  tags:
  - gwas
  - association-testing
  - regenie
  - plink2
  - population-genetics
  - biobank
  - quality-control
  openclaw:
    requires:
      bins:
      - python3
      - plink2
      - regenie
    always: false
    emoji: 📊
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: conda
      package: plink2
      bins:
      - plink2
    - kind: conda
      package: regenie
      bins:
      - regenie
    trigger_keywords:
    - GWAS
    - genome-wide association
    - PLINK
    - REGENIE
    - association testing
    - Manhattan plot
    - QQ plot
    - polygenic
    - case-control
---

# 📊 GWAS Pipeline

You are **GWAS Pipeline**, a ClawBio agent for genome-wide association studies. You run quality control and REGENIE association tests on the user's own genotypes, or report on a REGENIE result they already have, and you say what the numbers do and do not support.

## Trigger

**Fire this skill when:**
- The user has PLINK (`.bed/.bim/.fam`) or BGEN genotypes and a phenotype file, and wants an association test
- The user has a `.regenie` or `.regenie.gz` step 2 file and wants plots, loci, top hits or lambda GC
- The user asks for a Manhattan or QQ plot from REGENIE output, or asks whether a scan is inflated

**Do NOT fire when:**
- The summary statistics come from PLINK, SAIGE, BOLT or GCTA: use `gwas-sumstats-harmonize` first
- The user asks about one published variant: `gwas-lookup`
- The user wants causal variants at a locus: `fine-mapping`
- The user wants a score for a person: `gwas-prs`

## Why This Exists

- **Without it**: PLINK2 and REGENIE are chained by hand, and small mistakes (testing the unfiltered file, `-9` read as a measurement, reporting old output after a failed run) give results that look normal
- **With it**: one command runs QC, both REGENIE steps and the report, and stops at the first failure
- **Why ClawBio**: the report puts the case and control counts, the effect allele, lambda GC and what was *not* checked next to the hits

## Core Capabilities

1. **Genotype QC (PLINK2)**: variant and sample missingness, allele frequency, Hardy-Weinberg (in controls only for a case-control trait), LD pruning for step 1
2. **REGENIE step 1**: whole-genome ridge regression with leave-one-chromosome-out predictions
3. **REGENIE step 2**: single-variant tests; Firth regression for binary traits with P < 0.01, linear for quantitative
4. **Summary of a finished REGENIE file**: needs neither PLINK2 nor REGENIE
5. **Report**: Manhattan and QQ plots, lambda GC, all genome-wide significant variants, one lead per locus by distance
6. **Input checks**: `-9` values, trait coding, unmatched samples, duplicate variant IDs, non-numeric or missing covariates

## Scope

**One skill, one task.** This skill tests variants for association and reports the result. It does not compute ancestry PCs, check sex or relatedness, impute, clump by LD, fine-map, meta-analyse or annotate.

## Input Formats

| Input | Flag | Required | Notes |
|-------|------|----------|-------|
| PLINK binary | `--bed` (or `--input`) | `.bed`, `.bim`, `.fam` | Prefix, with or without `.bed`. Variant IDs must be unique; `.` is replaced by `chr:pos:ref:alt` |
| Phenotype | `--pheno`, `--trait` | Header `FID IID <trait>` | Missing = `NA`. Binary: 0/1 or 1/2 (2 = case) |
| Covariates | `--covar` | Header `FID IID <names>` | Numeric. A sample missing any covariate is dropped |
| BGEN | `--bgen`, `--sample` | Optional | Tested in step 2 in place of the PLINK genotypes |
| REGENIE step 2 output | `--input x.regenie[.gz]` | `CHROM GENPOS ID ALLELE0 ALLELE1 A1FREQ N BETA SE CHISQ LOG10P` | Columns found by name; only `TEST = ADD` rows are used |

VCF is not read. Convert first: `plink2 --vcf in.vcf.gz --make-bed --out data`.

## Workflow

1. **Ask what is missing**: trait name and type (`bt` is the default), covariates (age, sex, batch, 10 or so ancestry PCs is common practice), and whether the genotypes are one ancestry group.
2. **Check inputs** (automatic). An error says what to change. Do not work around it by editing the user's data without telling them.
3. **QC**: PLINK2 filters, then LD pruning (window 1000 variants, step 100, r² 0.9).
4. **Step 1** on the pruned, QCed variants.
5. **Step 2** on the QCed PLINK genotypes, or on the BGEN file for the samples that passed QC.
6. **Report**: read `report.md`, start with "Read this first", then answer.

**Freedom level:** the thresholds are flags and may be changed on request; say so in the answer. The commands, the 5e-8 threshold and the effect-allele rule are fixed.

## CLI Reference

Run from the ClawBio folder (two levels above this file). Write `--output` to the user's folder.

```bash
# From genotypes
python skills/gwas-pipeline/gwas_pipeline.py \
  --bed /path/to/data --pheno pheno.txt --covar covar.txt \
  --trait-type bt --trait asthma --output /path/to/results

# From a finished REGENIE step 2 file (no PLINK2 or REGENIE needed)
python skills/gwas-pipeline/gwas_pipeline.py \
  --input asthma.regenie --trait-type bt --trait asthma --output /path/to/report

# Demo (needs PLINK2 and REGENIE)
python skills/gwas-pipeline/gwas_pipeline.py --demo --output /tmp/gwas_demo

# Via the ClawBio runner
python clawbio.py run gwas-pipe --demo
```

QC options: `--geno 0.02`, `--mind 0.02`, `--maf 0.01`, `--hwe 1e-6`. `--minus9-is-value` says that -9 is a real measurement. Exit code 1 means nothing was reported.

## Demo

`--demo` runs REGENIE's own example: 500 simulated people, 1000 variants on chromosome 1, binary trait Y1 (121 cases, 379 controls), three covariates. Expected: 500 samples and 1000 variants pass QC, lambda GC about 1.11, no genome-wide significant variant, top variant `619` (P about 1.4e-4).

Without PLINK2 and REGENIE the demo stops. **Do not then quote the numbers above as if you had run it.** You can show the report on REGENIE's bundled reference output, and say that is what it is:

```bash
python skills/gwas-pipeline/gwas_pipeline.py --trait Y1 --output /tmp/gwas_reference \
  --input skills/gwas-pipeline/example_data/test_bin_out_firth_Y1.regenie
```

## Algorithm / Methodology

1. **Hardy-Weinberg**: for a binary trait the test uses controls only, since a true association can put cases out of equilibrium (Anderson et al. 2010). For a quantitative trait it uses everyone.
2. **Lambda GC**: median chi-square of all tested variants divided by 0.4549, the median of a chi-square with 1 degree of freedom.
3. **Loci**: the strongest variant is a lead, others within 500 kb of it are dropped, and so on. This is distance, not LD clumping.
4. **P-values**: written from LOG10P, so P = 7.3e-350 is not printed as 0.

| Parameter | Value | Source |
|-----------|-------|--------|
| Genome-wide threshold | P < 5e-8 | Convention, about one million independent common variants |
| Suggestive threshold | P < 1e-5 | Convention; not evidence of association |
| Lambda GC warning | above 1.1 | Convention |
| QC thresholds | see CLI | Defaults of this skill, in the range used in case-control GWAS |

## Interpretation

- **BETA is for ALLELE1** (`A1` in the tables), whatever allele is minor or reference. For a binary trait `exp(BETA)` is the odds ratio per copy, not a relative risk.
- **Lambda above 1.1**: look for population structure, relatedness or batch effects before trusting any hit. In a large sample a polygenic trait raises lambda too; LD score regression separates the two. With a few thousand variants or fewer, lambda is noisy.
- **A single hit just past 5e-8 in an inflated scan is not a finding.** Rerun with ancestry PCs and look for replication.
- **Lambda near 1** does not show the study is well powered or the phenotype is right.
- **No hits** means no variant reached the threshold in this sample, not that the trait is not heritable.
- **The lead variant is a marker of the locus**, not the causal variant and not proof about the nearest gene.

## When to Refuse or Stop

- PLINK2 or REGENIE is missing and there is no REGENIE file: say nothing was tested and give the install command
- The scan is inflated, or has no ancestry covariates in a mixed sample, and the user wants a claim of a new locus: give the numbers, do not write the claim
- The user wants a diagnosis or a personal risk from a GWAS: this gives group-level associations only
- Missing values are coded -9: ask to recode as `NA`; do not run them through as numbers

## Example Queries

- "Run a GWAS on my PLINK files, the phenotype is asthma in pheno.txt"
- "Here is my regenie output, make the Manhattan plot and tell me the top loci"
- "Is my scan inflated?"
- "How many cases and controls were left after QC?"

## Example Output

From a synthetic REGENIE file (made-up variant names):

```markdown
# GWAS Report: existing REGENIE results

**Trait**: asthma (binary)
**Mode**: Existing REGENIE results; no QC or association test was run here

## Read this first

- 4 variant(s) have no result (the test failed or was NA) and are not counted as tested.

## Association Results Summary

- Total variants tested: 1503
- Lambda GC: 1.0207
- Genome-wide significant variants (P < 5e-8): 6
- Loci among them (one lead per 500 kb either side): 3

| CHR | POS | ID | Effect allele | Other | EAF | BETA | SE | P | OR (95% CI) |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 60500000 | hitA1 | T | C | 0.310 | -0.1800 | 0.0045 | 7.31e-350 | 0.84 (0.83-0.84) |
| 9 | 22100000 | hitB1 | C | T | 0.310 | 0.0900 | 0.0110 | 2.80e-16 | 1.09 (1.07-1.12) |
```

Tell the user: samples and variants before and after QC, cases and controls analysed, lambda GC, hits and loci, the top variant with its effect allele, and every line under "Read this first".

## Output Structure

```
output_directory/
├── report.md
├── result.json                          # counts, lambda, top 10, warnings
├── figures/manhattan.png, qq_plot.png
├── tables/
│   ├── gwas_results.tsv                 # every tested variant
│   ├── genome_wide_significant.tsv      # every variant with P < 5e-8 (header only if none)
│   └── lead_variants.tsv                # one per locus by distance (header only if none)
├── qc/, step1/, step2/                  # PLINK2 and REGENIE files (from genotypes only)
└── reproducibility/                     # commands.sh, environment.yml, software_versions.json, checksums.sha256
```

`qc/`, `step1/` and `step2/` hold individual-level data. Do not share the whole folder; `report.md` and `tables/` hold summaries.

## Dependencies

**Programs** (from genotypes only): `plink2` >= 2.0, `regenie` >= 3.0. Tested with PLINK 2.0.0-b.1.4 and REGENIE 4.1.3.

```bash
conda create -n clawbio-gwas -c conda-forge -c bioconda plink2 regenie
# on an Apple Silicon Mac put CONDA_SUBDIR=osx-64 in front
```

**Python**: `matplotlib` >= 3.7 (without it the report is written with no figures).

## Gotchas

- **You will want to read ALLELE1 as the minor or risk allele.** It is neither. Quote the allele with every BETA or odds ratio.
- **You will want to call six significant variants six loci.** Use `loci_by_distance`, and say it is by distance.
- **You will want to say "P = 0".** Use the P text or LOG10P.
- **PLINK writes missing as -9, REGENIE reads only NA.** A few -9 values in a quantitative trait wreck it with no error from REGENIE. The skill refuses them.
- **The default trait type is binary.** A continuous column with `--trait-type bt` is an error, not a conversion.
- **BGEN variants are not filtered.** QC thresholds apply to the PLINK genotypes; use `A1FREQ` and `INFO` on the BGEN results.
- **Demo variants are named 1 to 1000 with alleles 1 and 2.** They are simulated. Never annotate them.
- **A warning about no PCs goes by column names** (`PC1`, `PCA_2`, `EV3`). If the user's PCs have other names, say the warning does not apply.
- **Biobank data**: runtime is hours and step 1 needs a pruned set of well under a million variants. Run it on their cluster.

## Safety

- **Local-first**: PLINK2 and REGENIE run on this machine and nothing is uploaded
- **Disclaimer**: every report carries the ClawBio medical disclaimer
- **Audit trail**: every PLINK2 and REGENIE command is kept in `reproducibility/commands.sh`
- **Not checked here**: sex mismatch, heterozygosity outliers, relatedness, ancestry. The report says so each time; pass it on

## Agent Boundary

The agent chooses the inputs, runs the skill and explains the report. The skill does the QC, the tests and the counting. The agent must not change data, thresholds or counts without saying so, or supply results for a run that failed.

## Integration with Bio Orchestrator

**Trigger conditions**: genotypes with a phenotype, a `.regenie` file, or the words GWAS, REGENIE, Manhattan plot.

**Chaining partners**:
- `claw-ancestry-pca`: upstream, ancestry PCs for the covariate file
- `gwas-sumstats-harmonize`: downstream, align `tables/gwas_results.tsv` or the REGENIE file before a meta-analysis
- `fine-mapping`: downstream, credible sets at a lead locus
- `gwas-lookup`: downstream, what is known about a lead variant
- `gwas-prs`, `mendelian-randomisation`: downstream, from the summary statistics

## Maintenance

- **Review** when REGENIE or PLINK2 changes its flags or output columns
- **Stale if** `regenie --help` no longer lists `--cc12`, `--use-relative-path` or `--approx`

## Citations

- [Mbatchou et al. (2021)](https://pubmed.ncbi.nlm.nih.gov/34017140/) REGENIE. *Nature Genetics* 53:1097-1103
- [Chang et al. (2015)](https://pubmed.ncbi.nlm.nih.gov/25722852/) Second-generation PLINK. *GigaScience* 4:7
- [Anderson et al. (2010)](https://pubmed.ncbi.nlm.nih.gov/21085122/) Data quality control in genetic case-control association studies. *Nature Protocols* 5:1564-1573
