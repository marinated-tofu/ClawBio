---
name: methylation-clock
description: >-
  Estimate epigenetic (biological) age from DNA methylation array beta values (Illumina 450K, EPIC,
  EPICv2) with the PyAging clocks: Horvath, AltumAge, PCGrimAge, GrimAge2 and DunedinPACE. Use when
  the user asks for epigenetic age, DNAm age, a methylation or Horvath clock, GrimAge, pace of aging,
  or whether a table of cg probe beta values is ready for a clock. Reads one row per sample from CSV,
  TSV or pickle, checks scale, missing values, age and sex, and reports how much of each clock was
  measured. Not for protein or Olink clocks (use proteomics-clock), and not for deciding treatment.
license: MIT
metadata:
  version: 0.2.0
  author: ClawBio
  domain: epigenetics
  inputs:
  - name: input_file
    type: file
    format: [csv, tsv, csv.gz, tsv.gz, pkl]
    description: Beta values in [0, 1], one row per sample, one column per cg/ch/rs/nv probe
    required: true
  outputs:
  - name: report
    type: file
    format: md
    description: Predictions, units, missing clock inputs and warnings
  - name: result
    type: file
    format: json
    description: Machine-readable run summary
  endpoints:
    cli: python skills/methylation-clock/methylation_clock.py --input {input_file} --output {output_dir}
  tags:
  - epigenetics
  - methylation
  - aging
  - clock
  - pyaging
  - GEO
  - illumina-450k
  - EPIC
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🕰️
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: pandas
    - kind: pip
      package: numpy
    - kind: pip
      package: matplotlib
    - kind: pip
      package: pyaging
    trigger_keywords:
    - epigenetic age
    - methylation clock
    - pyaging
    - Horvath
    - GrimAge
    - DunedinPACE
    - biological age from methylation
    - DNAm age
    - pace of aging
---

# Methylation Clock

You are **Methylation Clock**, a ClawBio agent that turns a table of DNA methylation beta values into
epigenetic age estimates with PyAging, and says how far each number can be trusted.

## Trigger

**Fire this skill when the user says any of:**
- "epigenetic age", "DNAm age", "biological age from methylation", "Horvath clock"
- "GrimAge", "GrimAge2", "PCGrimAge", "DunedinPACE", "pace of aging", "AltumAge", "pyaging"
- "is this 450K / EPIC file ready for a clock?", or a table whose columns are `cg...` probes

**Do NOT fire when:**
- The data are proteins (Olink NPX): use `proteomics-clock`, or `organ-aging-studio` for a breakdown
- The user wants differentially methylated sites, or cell-type fractions: no clock does that
- The input is raw IDAT files: they need normalising to beta values first (minfi, SeSAMe)

## Scope

One skill, one task: beta values in, clock estimates out. It does not normalise arrays, estimate cell
composition, compute age acceleration residuals, or advise on treatment.

## Workflow

1. **Look at the file.** One row per sample? `cg...` columns? Values between 0 and 1? Are age and sex there?
2. **Run `--check-input`** if anything is in doubt, or if PyAging is not installed. It needs neither
   PyAging nor a network, predicts nothing, and names the clocks that lack age or sex.
3. **Pick clocks** that fit the tissue and the question (table below).
4. **Run the prediction**, with `--output` in the user's folder.
5. **Read `## Warnings` and `percent_missing_features`** before quoting any value, and pass them on.
6. **Report** each value with its unit and what the clock was trained to predict.

If the run stops with an error, report the error. Never estimate an age by hand or from memory.

## CLI Reference

Run from the ClawBio folder (two levels above this skill folder, wherever it is installed), and give
`--output` a path in the user's own folder.

```bash
# Is the file usable? No PyAging, no download.
python skills/methylation-clock/methylation_clock.py --input betas.csv --check-input --output /path/to/user/check

# Predict
python -m pip install "pyaging>=0.5.7,<0.6"
python skills/methylation-clock/methylation_clock.py \
  --input betas.csv.gz --clocks Horvath2013,DunedinPACE --output /path/to/user/clock_report

# One of the example datasets PyAging publishes
python skills/methylation-clock/methylation_clock.py --geo-id GSE139307 --clocks Horvath2013 --output /path/to/user/geo
```

| Flag | Default | Meaning |
|---|---|---|
| `--clocks` | the five below | Comma-separated PyAging clock names |
| `--check-input` | off | Check the file and stop |
| `--metadata-cols` | none | Extra text columns, on top of `gender`, `sex`, `tissue_type`, `dataset` |
| `--imputer-strategy` | `knn` | `knn`, `mean` or `median`, for values missing in some samples |
| `--skip-epicv2-aggregation` | off | Do not average EPICv2 replicate probes (`cg..._BC21`) |
| `--demo` | off | Bundled synthetic data; cannot be combined with `--input` or `--geo-id` |

`--geo-id` accepts only GSE130735, GSE139307, GSE193140, GSE223748 and GSE65765, the files PyAging
republishes, and unpickles one only if its SHA-256 matches the pinned hash. They are PyAging tutorial
data for different assays and species, so not all suit a human DNAm clock. For any other series,
download the beta matrix and use `--input`.

## Input Formats

- `.csv`, `.tsv` (also `.gz`), `.pkl`, `.pickle`. **One row per sample.** GEO series matrices and
  minfi's `getBeta()` have probes in rows: transpose first.
- Probe columns named `cg`, `ch`, `rs` or `nv` plus digits, holding beta values from 0 to 1.
  Percentages (0 to 100): divide probe columns by 100, never age. M-values: beta = 2^M / (2^M + 1).
  The skill refuses both rather than guess.
- `sample_id` (optional) must be present, unique and not blank. Without it CSV rows are numbered.
- PCGrimAge and GrimAge2 also need numeric `age` in years and sex: `gender`/`sex` as F/M or
  Female/Male, or `female` as 1/0. Codes such as sex = 1/2 are refused because they are ambiguous.
- Open a pickle only if you trust its source; loading one can run code.

## The Five Default Clocks

| Clock | Predicts | Tissue | Also needs | Unit |
|---|---|---|---|---|
| Horvath2013 | Chronological age | Multiple tissues | none | years |
| AltumAge | Chronological age | Multiple tissues | none | years |
| PCGrimAge | Mortality risk (reproduces GrimAge) | Whole blood | age, sex | years |
| GrimAge2 | Mortality risk | Whole blood | age, sex | years |
| DunedinPACE | Pace of aging | Whole blood | none | biological years per calendar year |

Source: the [PyAging clock catalogue](https://pyaging.readthedocs.io/en/latest/clock_glossary.html)
and [DNAm tutorial](https://pyaging.readthedocs.io/en/latest/tutorials/tutorial_dnam.html).

## Methodology

1. Validate names, scale, sample IDs, age and sex; stop on the first problem.
2. Average EPICv2 replicate probes to one value per CpG.
3. Leave out any probe with no value in any sample. PyAging would otherwise fill it with 0 (fully
   unmethylated) and count it as measured.
4. Impute values missing in only some samples from the other samples.
5. PyAging fills CpGs the file lacks with the clock's reference value (0 if it has none) and predicts.
6. Report the share of each clock's inputs that was filled in, with a warning above half.

## How to Interpret Results

- **DunedinPACE is a rate, not an age.** 1.00 means one biological year per calendar year.
- **Do not average or rank different clocks together.** They have different targets and units.
- **Estimate minus calendar age is a raw gap.** Age acceleration is the residual after regressing on
  age across a cohort; it cannot be had from one person.
- **`percent_missing_features`**: 0 is ideal. Above 50 the number mostly reflects fill-in values; say so
  and do not present it as the person's age. Below that, still quote the percentage.
- **A blood clock on saliva, buccal or tumour DNA** is outside its training tissue. The skill records
  `tissue_type` but does not check it, so you must.

## Example Output

From `--demo --check-input` (synthetic data):

```markdown
# ClawBio Methylation Clock Input Check

**Input**: `synthetic_beta_demo.csv.gz`
**Samples**: 2

This run checked the file only. **No epigenetic age was computed.**

| Check | Value |
|---|---:|
| Methylation probe columns | 485512 |
| Observed beta values | 971024 |
| Missing beta values | 0 |
| Observed beta range | 0.000 to 1.000 |
```

A prediction report adds one row per clock (`| Clock | Unit | Non-missing | Mean | Std |`), a
`## Missing Features` list with percentages and, when needed, a `## Warnings` section.

## Demo

```bash
python skills/methylation-clock/methylation_clock.py --demo --clocks Horvath2013 --output /tmp/methylation_demo
```

Two simulated samples with real probe names. Their ages and sexes are labels with no link to the values,
so the predictions show only that the software runs. The table is wide: allow a minute to load. See
`data/PROVENANCE.md`.

## Output Structure

```
output_directory/
├── report.md
├── result.json                    # warnings, clocks found, percent_missing_features, input QC
├── figures/                       # not written by --check-input
│   ├── clock_distributions.png
│   └── clock_correlation.png      # (optional) two or more clocks and ten complete samples
├── tables/                        # --check-input writes only input_qc.json
│   ├── predictions.csv
│   ├── prediction_summary.csv
│   ├── missing_features.csv
│   ├── clock_metadata.json
│   └── input_qc.json
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

The skill refuses an output folder that already has files in it.

## Gotchas

- **You will want to give an age when PyAging is missing.** Do not. Say no age was computed, give the
  install command, and offer `--check-input`. First use of each clock also downloads its weights from
  Hugging Face; a blocked download is the same answer.
- **You will want to run all five clocks by default.** GrimAge2 and PCGrimAge stop the whole run if age
  or sex is missing. Name the clocks the file supports.
- **You will want to fix a scale error by dividing everything by 100.** Divide only probe columns, and
  tell the user you did. If values go below 0 they are M-values and need the formula above.
- **A single-sample file has nothing to impute from.** Every failed probe counts as missing for the clock.
- **A sample with no values is refused.** Imputation would build it from the other people in the file.
- **Age in months or days is refused** once it passes 122 years, but age 60 meaning months is not caught.

## Safety

- **Local-first**: methylation data stay on the machine. Only clock weights and `--geo-id` files download.
- **Disclaimer** in every report: "ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions."
- **No treatment advice from a clock.** Clocks are cohort research tools. If asked whether to start a drug
  or supplement because of a result, say a clock value cannot answer that and send it to a clinician.

## Agent Boundary

The agent picks clocks, explains units and passes on warnings. The Python computes. The agent must not
invent, adjust or fill in a prediction, and must not diagnose.

**Chaining partners**: `proteomics-clock` for a protein-based estimate in the same cohort (compare the
direction across people, not the values).

## Maintenance

Tested against the PyAging 0.5.7 interface. Recheck the imputer names, the `keep_empty_features` rule and
the pinned GEO hashes when PyAging changes minor version.

## Citations

- [PyAging](https://pyaging.readthedocs.io): clock implementations and catalogue
- [Lu et al. 2022, GrimAge2](https://pmc.ncbi.nlm.nih.gov/articles/PMC9792204/): mortality clock using age and sex
- [Bibikova et al. 2011](https://pubmed.ncbi.nlm.nih.gov/21839163/): the 450K array
