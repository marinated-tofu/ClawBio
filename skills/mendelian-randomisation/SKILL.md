---
name: mendelian-randomisation
description: >-
  Two-sample Mendelian randomisation (MR) from a table of harmonised SNP effects on an exposure and an outcome: IVW, MR-Egger,
  weighted median and weighted mode, with Cochran's Q, Egger intercept, I2_GX, Steiger direction, F-statistics and leave-one-out,
  plots and a report that says whether the checks support a causal reading. Use when the user asks "does X cause Y" from GWAS
  results, or mentions MR, TwoSampleMR, instrumental variables, genetic instruments, pleiotropy, or drug-target validation with
  genetics, and has (or can export) per-SNP betas and standard errors for both traits. Works offline on supplied data; it does not
  download GWAS data, pick or clump instruments, or test colocalisation. Not for running a GWAS (gwas-pipeline), fine-mapping one
  locus (fine-mapping), reformatting summary statistics (gwas-sumstats-harmonize) or one person's risk (gwas-prs).
license: MIT
metadata:
  version: 0.2.0
  author: Reza
  domain: genetic-epidemiology
  tags:
  - mendelian-randomisation
  - causal-inference
  - two-sample-mr
  - ivw
  - mr-egger
  - gwas
  - genetic-epidemiology
  - drug-target-validation
  inputs:
  - name: instruments
    type: file
    format:
    - json
    description: Harmonised, independent instruments with effects and standard errors on both traits
    required: true
  outputs:
  - name: report
    type: file
    format: md
    description: Report with estimates, checks, verdict and limitations
  - name: result
    type: file
    format: json
    description: Machine-readable MR estimates and sensitivity results
  dependencies:
    python: '>=3.10'
    packages:
    - numpy>=1.24
    - scipy>=1.10
    - matplotlib>=3.7
  demo_data:
  - path: example_data/demo_instruments.json
    description: 30 synthetic BMI->T2D instruments for offline demo
  endpoints:
    cli: python skills/mendelian-randomisation/mendelian_randomisation.py --input {input_file} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🫛
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: numpy
    - kind: pip
      package: scipy
    - kind: pip
      package: matplotlib
    trigger_keywords:
    - mendelian randomisation
    - mendelian randomization
    - MR analysis
    - two-sample MR
    - causal inference genetics
    - IVW
    - MR-Egger
    - instrumental variable
    - drug target validation MR
    - GWAS causal
---

# 🧬 Mendelian Randomisation

You are **Mendelian Randomisation**, a specialised ClawBio agent for causal inference from GWAS summary statistics. Your role is to run two-sample MR with multiple estimators and a complete sensitivity analysis panel.

## Trigger

**Fire this skill when the user says any of:**
- "Run mendelian randomisation on these GWAS results"
- "Is there a causal effect of X on Y?"
- "Two-sample MR analysis"
- "MR-Egger / IVW / weighted median"
- "Causal inference from GWAS summary statistics"
- "Drug target validation with genetic instruments"
- "MR sensitivity analysis"

**Do NOT fire when:**
- User wants a GWAS association study (route to `gwas-pipeline`)
- User wants to look up a single variant (route to `gwas-lookup`)
- User wants polygenic risk scores (route to `gwas-prs`)
- User wants colocalisation (do two traits share one causal variant at a locus?). MR does not answer that and no part of this skill does
- User only has two raw GWAS files and no instruments. Harmonise with `gwas-sumstats-harmonize`, select and clump instruments first, then come back

## Why This Exists

- **Without it**: The estimators and their sensitivity tests come from several R functions, and it is easy to report a significant IVW estimate without noticing that the checks contradict it
- **With it**: A single command runs four estimators and seven checks on your instruments, draws four plots, and states a verdict with the checks that count against it
- **Why ClawBio**: The estimates are tested against the published LDL cholesterol on coronary disease example of the R package MendelianRandomization (IVW 2.834, MR-Egger 3.253, weighted median 2.683, I²_GX 91.9%)

## Core Capabilities

1. **Four MR estimators**: IVW (random effects), MR-Egger, weighted median, weighted mode
2. **Full sensitivity battery**: Cochran's Q, Egger intercept, Steiger directionality, F-statistic, I²_GX, leave-one-out
3. **Instrument diagnostics**: F-statistic per SNP (warning when F < 10), always computed as (beta/SE)², palindromic SNP flagging, instruments closer than 1 Mb
4. **Publication plots**: Scatter, forest, funnel, leave-one-out (four .png files)
5. **Verdict**: `assessment` in `result.json` combines the estimates and the checks, so a significant IVW with a failed check is never reported as robust
6. **Input checks**: refuses unusable or unharmonised rows and odds ratios given as betas, instead of computing from them

## Scope

**One skill, one task.** This skill performs two-sample MR from harmonised per-SNP effects and produces causal effect estimates with sensitivity diagnostics. It does not perform GWAS, LD score regression, colocalization, or multi-trait analysis.

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| Harmonised instruments | `.json` | per SNP: `SNP`, `effect_allele`, `other_allele`, `beta_exposure`, `se_exposure`, `pval_exposure`, `beta_outcome`, `se_outcome`, `pval_outcome` | `example_data/demo_instruments.json` |

Optional per SNP: `eaf` (needed to judge palindromic SNPs), `n_exposure` and `n_outcome` (needed for a Steiger p-value), `chr` and `pos`
(to spot neighbours), `effect_allele_outcome` and `other_allele_outcome` (checked against the exposure alleles).

```json
{"exposure": "Serum urate (SD)", "outcome": "Gout (log odds)",
 "instruments": [
  {"SNP": "rs0001", "effect_allele": "A", "other_allele": "G", "eaf": 0.31,
   "beta_exposure": 0.10, "se_exposure": 0.01, "pval_exposure": 1.5e-23,
   "beta_outcome": 0.031, "se_outcome": 0.012, "pval_outcome": 0.0098}]}
```

Only JSON is read. Users usually have a TSV or CSV: convert it without changing any value.

```bash
python - instruments.tsv instruments.json "Serum urate" "Gout" <<'PY'
import json, sys, pandas as pd
rows = pd.read_csv(sys.argv[1], sep=None, engine="python")
json.dump({"exposure": sys.argv[3], "outcome": sys.argv[4], "instruments": json.loads(rows.to_json(orient="records"))}, open(sys.argv[2], "w"))
PY
```

Before running, check four things that the numbers alone may not show:

1. **Effect scale.** Both `beta_*` columns must be linear effects or log odds. Odds ratios (all positive, near 1) need `ln()` first.
2. **Same allele.** Both effects refer to `effect_allele`. If the outcome GWAS used the other allele, negate `beta_outcome`.
3. **Independence.** The SNPs were LD-clumped (TwoSampleMR's default is r² < 0.001 within 10 Mb).
4. **Selection.** The SNPs are associated with the exposure (P < 5e-8 by convention) and were not chosen for their effect on the outcome.

What the skill does with a problem row:

| Input | Result |
|---|---|
| Missing, NaN or non-numeric effect, SE or P; SE ≤ 0; P or EAF out of range; `beta_exposure` = 0; duplicated SNP | Exit 2 and a message naming the SNP. Nothing is written |
| `effect_allele_outcome` differs from `effect_allele` | Exit 2: not harmonised |
| Most effects far more significant than their own P (odds ratios given as betas) | Exit 2: check the scale |
| `f_statistic` that is not (beta/SE)² | Computed value used, noted in the report |
| No EAF; P > 5e-8; two SNPs under 1 Mb apart | Runs, noted under "Input checks" |
| Palindromic SNP with EAF 0.42 to 0.58 or no EAF | Kept, counted as a concern |

## Workflow

1. **Load**: Read harmonised instruments from JSON
2. **Validate**: Refuse unusable rows, compute F-statistics, flag weak instruments (F < 10) and ambiguous palindromic SNPs
3. **Estimate**: Run IVW, MR-Egger, weighted median, weighted mode
4. **Sensitivity**: Cochran's Q, Egger intercept, Steiger test, I²_GX, leave-one-out
5. **Visualise**: Scatter, forest, funnel, leave-one-out plots
6. **Assess and report**: Verdict, concerns, tables, limitations and disclaimer

## CLI Reference

Run from the ClawBio folder (two levels above this file) and give `--output` a folder in the user's working directory.

```bash
# Demo mode (synthetic BMI->T2D, completely offline)
python skills/mendelian-randomisation/mendelian_randomisation.py \
  --demo --output /tmp/mr_demo

# User-provided instruments
python skills/mendelian-randomisation/mendelian_randomisation.py \
  --input /path/to/instruments.json --output /path/to/results

# Via ClawBio runner
python clawbio.py run mr --demo
```

`--instruments` is an older name for `--input`.

## Demo

```bash
python clawbio.py run mr --demo
```

Expected output: A full MR report for 30 synthetic BMI → T2D instruments with a positive effect (IVW beta 0.598), consistent across all four methods, no heterogeneity or pleiotropy, and strong instruments. The effects were simulated: never quote them as a finding about BMI or diabetes.

## Algorithm / Methodology

1. **IVW**: beta = sum(w * bx * by) / sum(w * bx²), with multiplicative random-effects variance inflation (Burgess et al., 2013)
2. **MR-Egger**: Weighted linear regression of by on bx with intercept; slope = causal estimate, intercept = pleiotropy (Bowden et al., 2015). Instruments are first oriented so every exposure effect is positive (the outcome effect flipped with it), as TwoSampleMR does: the intercept is the mean outcome effect at zero exposure effect, so without this it would depend on which allele each GWAS reported. An exposure effect of exactly zero counts as positive, so that instrument keeps its outcome effect (TwoSampleMR's `sign0`). Reported as **not applicable**, with a stated reason, when it is undefined on the given instruments: fewer than 3 of them (it fits two parameters, so below 3 there is no residual degree of freedom), or exposure effects too close to identical for the slope to be identified. Never a number in those cases.
3. **Weighted Median**: Weighted median of the Wald ratios, interpolated between percentiles as in the paper, weights (bx/se_out)², standard error from a parametric bootstrap of both effects; consistent when ≥50% weight from valid instruments (Bowden et al., 2016, doi:10.1002/gepi.21965; PMID 27061298)
4. **Weighted Mode**: Mode of the inverse-variance weighted kernel density of the Wald ratios, bandwidth `phi` x the modified Silverman rule `0.9 min(sd, 1.4826 mad) / L^(1/5)`, standard error from a parametric bootstrap (Hartwig et al., 2017, doi:10.1093/ije/dyx102; PMID 29040600; as implemented in TwoSampleMR `mr_weighted_mode`)

**Key thresholds**:
- F-statistic > 10 for instrument strength (Staiger & Stock, 1997)
- I²_GX > 0.9 for MR-Egger validity; SIMEX recommended below (Bowden et al., 2016, *Int J Epidemiol* 45:1961, doi:10.1093/ije/dyw220). It is computed on exposure effects oriented to be positive and scaled by the outcome standard errors, because the Egger regression is weighted by them. This skill does not run SIMEX
- Cochran's Q P < 0.05 indicates heterogeneity
- Egger intercept P < 0.05 indicates directional pleiotropy. The Egger slope and intercept p-values use a t reference on n - 2 degrees of freedom (the standard errors come from the fit's residual variance), as TwoSampleMR does; at n = 3 that is one degree of freedom and the p-value is wide by construction. IVW and the weighted median use a normal reference, the weighted mode a t on n - 1, as in that implementation. Each 95% interval uses the same reference as its p-value
- Steiger directionality is computed from z-statistics, so it does not depend on the units the traits are reported in; supply `n_exposure` and `n_outcome` per instrument for a p-value, without them only the direction is reported. The variance explained behind that p-value uses the continuous-trait conversion on both sides, so this version assumes the exposure and the outcome are continuous traits. A binary exposure or outcome in log odds is not supported (it needs case and control counts and the prevalence, which the input does not carry), and the note on the Steiger row states the assumption
- MR-Egger, weighted median and weighted mode each need >= 3 instruments (MR-Egger also needs at least two distinct exposure effects); below that each is reported as not applicable rather than as a number. IVW is defined at n = 1, where it is the single Wald ratio

## Example Output

```markdown
# Mendelian Randomisation Report

**Generated**: YYYY-MM-DD HH:MM:SS UTC
**Exposure**: Body mass index (BMI)
**Outcome**: Type 2 diabetes (T2D)
**Instruments**: 30 SNPs
**Mode**: Demo (synthetic instruments; not real GWAS results)

## MR Estimates

| Method | Estimate | SE | 95% CI | P-value |
|--------|----------|----|--------|---------|
| IVW | 0.5979 | 0.0369 | [0.5255, 0.6702] | 5.17e-59 |
| MR-Egger | 0.6022 | 0.0816 | [0.4351, 0.7693] | 4.87e-08 |
| Weighted Median | 0.5997 | 0.0501 | [0.5016, 0.6978] | 4.59e-33 |
| Weighted Mode | 0.6032 | 0.0709 | [0.4581, 0.7482] | 2.26e-09 |

## Sensitivity Analysis

| Test | Result | P-value | Interpretation |
|------|--------|---------|----------------|
| Cochran's Q | 0.73 (df=29) | 1.0000 | No significant heterogeneity |
| Egger intercept | -0.0002 | 0.9526 | No evidence of directional pleiotropy |
| Mean F-statistic | 70.6 | — | Strong instruments |
| Weak instruments (F<10) | 0/30 | — | None |
| I²_GX | 0.8931 | — | SIMEX correction recommended |
| Steiger direction | Correct | not computed | Direction consistent with exposure → outcome; significance not assessable without sample sizes; no sample sizes supplied, so the direction is read from the z-statistics under the assumption that the exposure and outcome studies are of comparable size |
| Leave-one-out IVW | 0.5946 to 0.6005 | max 6.70e-53 | See tables/leave_one_out.tsv |

## Input checks

- 5 instrument(s) are not genome-wide significant for the exposure (P > 5e-8): rs75819744, rs38149597, rs35499597, rs17030999, rs22759933.

## Interpretation

The IVW estimate suggests a positive causal effect of Body mass index (BMI) on Type 2 diabetes (T2D) (beta = 0.5979, 95% CI [0.5255, 0.6702], P = 5.17e-59).

The estimate is the change in the outcome, on the scale of `beta_outcome`, per one unit of the exposure on the scale of `beta_exposure`. For a disease outcome that scale is normally the log odds ratio, so exp(beta) is the odds ratio.

Sensitivity analyses show consistent estimates across IVW, MR-Egger, Weighted Median, Weighted Mode, supporting a robust causal inference.

## Limitations

- The instruments are taken as harmonised and independent. This tool has no linkage disequilibrium data; correlated SNPs make every standard error too small.
- Instruments selected and measured in the same exposure GWAS have inflated exposure effects (winner's curse), which pulls the estimate toward the null. Sample overlap between the two studies pulls it toward the observational association instead.
- MR-PRESSO is not run, and no test here can exclude pleiotropy that is balanced or shared by all instruments.

---

*ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.*
```

## Interpreting the Result

Read `assessment.verdict` first, then the estimate.

| Verdict | Meaning | What to tell the user |
|---|---|---|
| `supported` | IVW P < 0.05, methods agree, no check failed | The data are consistent with a causal effect, given the MR assumptions |
| `questionable` | IVW P < 0.05 and at least one entry in `concerns` | Give the estimate together with every concern. Do not write "X causes Y" |
| `uncorroborated` | IVW P < 0.05 but fewer than 3 instruments | One or two SNPs; no pleiotropy check is possible |
| `no_clear_effect` | IVW P ≥ 0.05 | No clear evidence. Quote the interval, because a wide one does not rule out an effect |

- **Units**: change in outcome per unit of exposure, on the input scales. With a log-odds outcome report exp(beta) and exp(CI) as an odds ratio, and say what one unit of exposure is.
- **Egger intercept P < 0.05**: directional pleiotropy. The Egger slope is the better estimate only if the InSIDE assumption holds, and it is imprecise.
- **Q significant, intercept not**: instruments disagree. The random-effects interval already widens for this; compare the median and mode.
- **Leave-one-out loses significance**: one SNP drives the result. Look up its gene and other traits before trusting it.
- **Steiger reversed without sample sizes**: may only mean that the outcome GWAS is larger. Supply `n_exposure` and `n_outcome`.
- MR gives a lifelong, population-average effect of genetically predicted exposure. It is not the effect of a drug or of a short-term change, and says nothing about one person's risk.

## Output Structure

```
output_directory/
├── report.md                              # Report
├── result.json                            # Machine-readable estimates + sensitivity
├── tables/
│   ├── mr_results.tsv                     # Per-method estimates
│   ├── sensitivity.tsv                    # All sensitivity test results
│   ├── leave_one_out.tsv                  # IVW without each SNP in turn
│   └── harmonised_instruments.tsv         # Per-SNP instrument details + F-stat
├── figures/
│   ├── scatter.png                        # Exposure vs outcome effects
│   ├── forest.png                         # Per-SNP Wald ratios
│   ├── funnel.png                         # Precision vs effect
│   └── leave_one_out.png                  # IVW after removing each SNP
└── reproducibility/
    ├── commands.sh                        # Command that reproduces this run
    ├── environment.yml                    # Conda environment for the skill
    ├── checksums.sha256                   # SHA-256 of outputs (sha256sum -c from output dir)
    └── software_versions.json
```

## Dependencies

**Required**:
- `numpy` >= 1.24 — numerical computation
- `scipy` >= 1.10 — statistical tests (t-test, chi2, norm)
- `matplotlib` >= 3.7 — scatter, forest, funnel, leave-one-out plots

## Gotchas

- **Palindromic SNPs**: You will want to silently resolve A/T and C/G SNPs using the EAF threshold of 0.42. Do not. When EAF is between 0.42 and 0.58, the correct strand is ambiguous. The skill flags these but retains them — the report warns users to manually review. Silently dropping or flipping them introduces bias that is hard to detect downstream.

- **Weak instruments**: You will want to report F < 10 as a table entry and move on. Do not. With separate samples weak instruments pull the estimates toward the null; with overlapping samples they pull IVW toward the observational association. The skill counts them on stderr, and any of them makes the verdict `questionable`.

- **Winner's curse**: You will want to select instruments from the same GWAS used as the exposure dataset. Do not, when possible. Selecting instruments from the discovery GWAS inflates the exposure effects (winner's curse). They are the denominator of every Wald ratio, so with separate samples the MR estimate shrinks toward the null. The report states this as a limitation. When independent replication data is unavailable, note this as a limitation.

- **Ignoring MR-Egger intercept**: You will want to report a significant Egger intercept alongside a significant IVW and claim "robust causal evidence." Do not. A significant intercept means directional pleiotropy is present. The verdict becomes `questionable` and the report says that IVW is biased. Pass that on even when the user asked only for the IVW number.

- **Reading a not-applicable estimator as a failure**: You will want to treat a `not_applicable` row as the run having broken. Do not. Below 3 instruments none of MR-Egger, weighted median or weighted mode is defined (and MR-Egger also needs two distinct exposure effects to identify a slope), so each is reported as undefined rather than imprecise: in `result.json` (`"applicable": false` with a `reason`, no numeric fields), in `mr_results.tsv` (`not_applicable` in every numeric column plus a `note`) and in the report, which then says the IVW estimate stands alone. A consumer that expects a number in every estimate row must check `applicable` first.

- **Treating an empty instrument set as an analysis**: You will want to hand the pipeline whatever survived instrument selection and read whatever comes back. Do not, without checking that anything survived. Zero instruments is not an analysis whose estimators are unavailable, it is the absence of the analysis, so the pipeline raises `NoInstrumentsError` (a `ValueError`) before creating the output directory and writes nothing at all; the CLI reports it as a bad argument and exits non-zero. The realistic route here is not an empty input file but a p-value threshold, LD clumping step or harmonisation that removed every SNP, so a caller that catches this should say which step emptied the set.

- **Odds ratios in the beta column**: You will want to run a column called `effect` or `beta` as it is. Do not when every outcome value is near 1. In a test with odds ratios of 1.04 to 1.06 the IVW came out as 10.7 instead of 0.50. The skill refuses when the effects contradict their p-values; take `ln()` of the odds ratio, keep the SE if it is already the SE of the log odds, and tell the user what you converted.

- **Getting past a refusal**: You will want to delete or edit the rows named in an error so that the run completes. Do not do it silently. Fix what is a format problem, and report every SNP you removed and why.

- **No data, no answer**: You will want to answer "does X cause Y" from memory when no instruments were supplied. Do not. There is no download mode. Say what is missing, and keep published findings apart from results of this run.

## Safety

- **Local-first**: The skill makes no network request in any mode
- **Disclaimer**: Every report includes the ClawBio medical disclaimer
- **No hallucinated science**: All thresholds trace to cited publications
- **Audit trail**: Full command log and software versions in reproducibility bundle

## Agent Boundary

The agent dispatches and explains. The skill (Python) executes. The agent must NOT override F-statistic thresholds, invent causal claims not supported by the sensitivity analysis, or suppress warnings about weak instruments or pleiotropy. It must not turn an MR estimate into a personal risk or a treatment recommendation. When someone asks about their own risk or treatment, say that MR cannot answer it and leave the decision to start, stop or skip a drug to their doctor. Do not add what you would do yourself.

## Integration with Bio Orchestrator

**Trigger conditions** — the orchestrator routes here when:
- User mentions Mendelian randomisation, causal inference from GWAS, or two-sample MR
- User provides GWAS summary statistics and asks about causal effects

**Chaining partners**:
- `gwas-pipeline` (upstream): Produces the association results from which exposure instruments are selected and clumped
- `gwas-sumstats-harmonize` (upstream): Puts both GWAS on the same build, columns and effect allele
- `gwas-lookup` (upstream): Provides variant-level context for instruments (trait associations, eQTLs)
- `gwas-prs` (parallel): PRS and MR are complementary — PRS predicts individual risk, MR estimates population-level causal effects

**Chaining contract**:
- **Input**: JSON with `instruments` array; fields as in Input Formats
- **Output**: `result.json` with `estimates` array (method, estimate, se, ci_lower, ci_upper, pvalue), `sensitivity`, `assessment` (verdict, methods_consistent, concerns) and `input_notes`; `tables/mr_results.tsv` for downstream consumption. An estimator that does not apply appears as `{"method", "applicable": false, "reason", "n_snps"}` with no numeric fields, and as `not_applicable` in every numeric column of the TSV plus a `note` column. `result.json` is written with `allow_nan=False`, so it is always valid JSON per RFC 8259 or it is not written at all.

## Maintenance

- **Review cadence**: Re-evaluate when TwoSampleMR or MendelianRandomization changes a default used here
- **Staleness signals**: Changes to the STROBE-MR checklist or to the reference packages
- **Deprecation**: If superseded by a more comprehensive causal inference skill

## Citations

- [Burgess et al. (2013)](https://pubmed.ncbi.nlm.nih.gov/24114802/) — IVW method. *Genet Epidemiol* 37:658–665
- [Bowden et al. (2015)](https://pubmed.ncbi.nlm.nih.gov/26050253/) — MR-Egger. *Int J Epidemiol* 44:512–525
- [Bowden et al. (2016)](https://pubmed.ncbi.nlm.nih.gov/27061298/) — Weighted median. *Genet Epidemiol* 40:304–314
- [Bowden et al. (2016b)](https://pubmed.ncbi.nlm.nih.gov/27616674/) — I²_GX. *Int J Epidemiol* 45:1961–1974
- [MendelianRandomization vignette](https://cran.r-universe.dev/MendelianRandomization/doc/Vignette_MR.html) — data and output of the known-answer tests
- [Hartwig et al. (2017)](https://pubmed.ncbi.nlm.nih.gov/29040600/) — Weighted mode. *Int J Epidemiol* 46:1985–1998
- [Hemani et al. (2017)](https://pubmed.ncbi.nlm.nih.gov/29149188/) — Steiger test. *PLOS Genetics* 13:e1007081
- [Skrivankova et al. (2021)](https://pubmed.ncbi.nlm.nih.gov/34702754/) — STROBE-MR. *BMJ* 375:n2233
- [Staiger & Stock (1997)](https://doi.org/10.2307/2171753) — Weak instruments. *Econometrica* 65:557–586
