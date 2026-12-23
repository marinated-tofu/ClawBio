---
name: proteomics-clock
description: >-
  Predict biological age per organ (heart, brain, kidney, liver, immune and 18 more) from plasma Olink
  NPX data with the Goeminne et al. 2025 elastic net clocks, for one person or a cohort. Use when the
  user asks for organ age, organ-specific or proteomic aging clocks, Olink biological age, heart age or
  brain age from blood proteins, or the gap between predicted and real age. Reports how much of each
  clock was measured and warns when a number is not usable. For a protein-by-protein explanation of one
  result use organ-aging-studio; for DNA methylation clocks use methylation-clock; for case-control
  protein differences use affinity-proteomics.
license: MIT
compatibility: "Needs network access to raw.githubusercontent.com; on first use of each organ only, then cached"
metadata:
  version: 0.2.0
  author: Maria Dermit
  domain: proteomics
  tags:
  - proteomics
  - aging
  - olink
  - organ-clock
  - biological age
  - Goeminne
  inputs:
  - name: input_file
    type: file
    format:
    - csv
    - tsv
    - csv.gz
    - tsv.gz
    description: Olink NPX protein expression table (samples x proteins)
    required: true
  outputs:
  - name: report
    type: file
    format: md
    description: Organ aging analysis report
  - name: result
    type: file
    format: json
    description: Coverage, warnings and clocks found
  dependencies:
    python: '>=3.12'
    packages:
    - pandas>=2.0
    - numpy>=1.24
    - matplotlib>=3.7
    - seaborn>=0.12
    - requests>=2.28
  demo_data:
  - path: data/demo_olink_npx.csv.gz
    description: Synthetic 20-sample Olink NPX dataset (26 proteins)
  endpoints:
    cli: python skills/proteomics-clock/proteomics_clock.py --input {input_file} --output {output_dir}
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
      package: seaborn
    - kind: pip
      package: requests
    trigger_keywords:
    - proteomics clock
    - organ aging
    - proteomic clock
    - olink clock
    - organ clock
    - goeminne
    - plasma protein aging
    - organ-specific aging
---

# Proteomics Clock

You are **Proteomics Clock**, a ClawBio agent that applies the Goeminne et al. (2025) organ aging clocks to
Olink NPX data and says which of the resulting ages mean something.

## Trigger

**Fire this skill when the user says any of:**
- "organ age", "organ-specific biological age", "heart age / brain age from blood proteins"
- "proteomic clock", "Olink clock", "Olink aging", "plasma protein aging clock", "Goeminne"
- "who in my cohort has older organs than their real age?" with Olink data

**Do NOT fire when:**
- They ask which proteins drive one result: `organ-aging-studio` (same clocks, with the breakdown)
- The data are DNA methylation: `methylation-clock`
- They want proteins that differ between groups: `affinity-proteomics`

## Scope

One skill, one task: NPX in, organ ages out. No normalisation, group testing or diagnosis.

## Workflow

1. **Look at the file**: sample rows, gene-symbol columns, values near 0, an `age` column.
2. **Choose organs and generation.** Name the organs the user asked for; all 23 is the default.
3. **Run it.**
4. **Read `## Warnings` and the "Proteins used" column first.** Drop or caveat every organ they flag.
5. **Report** predicted age, calendar age and gap per person, with proteins used, for the usable organs.

## Input Formats

`.csv`, `.tsv`, either also `.gz`.

- One row per sample, a `sample_id` column, then one column per protein named by gene symbol (`NPPB`).
- **Values are Olink NPX: already log2, and centred near 0** in Olink Explore, where each plate's median is
  subtracted. Do not log-transform. Values centred near 3 to 5 (Olink Target 96, or no intensity
  normalisation) add years to every prediction; the report warns when the overall median is beyond 1.5.
- Olink's own export is long format (`SampleID`, `Assay`, `NPX`). Pivot it first; the skill refuses it.
- SomaLogic, mass spectrometry or z-scored data must be standardised and multiplied by the Table S3
  standard deviations of the paper first. Olink Explore 1536 data have their own reduced models (Table S5),
  which this skill does not include.
- `age` in years is optional and gives `tables/age_gap.csv`. Use `--age-column` if it has another name.

## CLI Reference

Run from the ClawBio folder (two levels above this skill folder, wherever it is installed), and give
`--output` a path in the user's own folder. It must be new or empty.

```bash
python skills/proteomics-clock/proteomics_clock.py \
  --input npx.csv --organs Heart,Kidney --generation gen1 --output /path/to/user/organ_age

# Coefficients already saved in ./clock_cache
CLAWBIO_CACHE=/path/to/user/clock_cache python skills/proteomics-clock/proteomics_clock.py \
  --input npx.csv --organs Heart --output /path/to/user/organ_age
```

| Flag | Default | Meaning |
|---|---|---|
| `--organs` | all 23 | Comma-separated, any case. Unknown names stop the run |
| `--generation` | `both` | `gen1` chronological age, `gen2` mortality |
| `--fold` | 1 | Which of 5 trained models. The authors suggest always using the first |
| `--no-convert-mortality` | off | Leave gen2 as a relative log hazard |
| `--age-column` | `age` | Calendar age in years |
| `--demo` | off | Bundled random data; cannot be combined with `--input` |

Organs: Adipose, Adrenal, Artery, Brain, Conventional, Esophagus, Female, Heart, Immune, Intestine, Kidney,
Liver, Lung, Male, Multi-organ, Muscle, Organismal, Pancreas, Pituitary, Salivary, Skin, Stomach, Thyroid.
Conventional uses all proteins, Organismal those not tied to an organ, Multi-organ those of any organ.

## Demo

```bash
python skills/proteomics-clock/proteomics_clock.py --demo --organs Heart,Brain,Liver --output /tmp/proteomics_demo
```

20 synthetic samples of random numbers with 26 real protein names. It shows a full clock (Heart, 7 of 7), a
thin one (Brain, 10 of 118) and an impossible one (Liver, 0 of 79). Its values centre on 3, so it also shows
the scale warning.

## Methodology

1. **Gen1**: age = intercept + sum(NPX x coefficient). Trained on calendar age in UK Biobank.
2. **Gen2**: relative log hazard = sum(NPX x coefficient). Cox model of time to death, no intercept.
3. **Gen2 to years**: age = (-4.801912 + hazard + 9.946138) / 0.0897861, so hazard 0 is the UK Biobank mean
   age of 57.29. The formula printed in the organAging README, `(-avg + x)/slope - intercept`, is not the
   inverse of its own Gompertz fit and gives 63.42 for hazard 0; this skill does not use it.
4. **A missing value counts as 0**, the training average, as the authors did with external data.
5. **Coverage** = proteins with a nonzero weight that are in the file / all with a nonzero weight.
   No such protein means no prediction. Below 50% (this skill's own cut-off) means a warning.

## How to Interpret Results

- **Proteins used is the first thing to read.** With few proteins the result slides to about 57 years for
  everyone, which looks believable. `Conventional` with 26 of 2,315 proteins gives 56.8 +/- 0.8.
- **Gen1 and gen2 answer different questions.** Gen1 asks "how old do these proteins look", gen2 "what
  mortality risk do they carry, on an age scale". Do not average them.
- **Gap or residual?** `gap_years` is predicted minus calendar age. Clocks pull towards the mean, so young
  people tend to get positive gaps and old people negative ones. Across a cohort use `residual_years`, which
  removes that trend; it is blank below 10 samples.
- **Female and Male** are protein sets named by the authors, not models for women and for men.
- **Treatment or time effects**: run each timepoint separately on data normalised together, then compare
  changes between groups. `examples/treatment_effect_covid.py` shows this on Filbin et al. 2021.
- The clocks were trained on UK Biobank plasma proteomes. UK Biobank recruited adults aged 40-69
  (Sudlow et al. 2015, PMC4380465), so ages outside that band are extrapolation; say so.

## Example Output

From the demo above:

```markdown
## Warnings

- No prediction, because none of the clock's weighted proteins is in the file: Liver gen1, Liver gen2.
- Brain gen1 used 10 of 118 weighted proteins (8%). The result is pulled towards the training mean of about 57 years; do not report it as this organ's age.

## Prediction Summary

| Organ | Generation | Unit | Proteins used | N | Mean | Std |
|---|---|---|---:|---:|---:|---:|
| Heart | gen1 | years | 7/7 | 20 | 67.68 | 3.78 |
| Brain | gen1 | years | 10/118 | 20 | 47.21 | 7.89 |
```

## Output Structure

```
output_directory/
├── report.md
├── result.json                  # coverage, warnings, clocks found
├── figures/
│   ├── organ_distributions.png
│   ├── organ_correlation.png    # (optional) two or more organs predicted
│   └── organ_heatmap.png
├── tables/
│   ├── predictions_gen1.csv     # (optional) only for a generation that was run
│   ├── predictions_gen2.csv     # (optional)
│   ├── age_gap.csv              # (optional) needs an age column
│   ├── coverage.csv
│   ├── prediction_summary.csv
│   ├── missing_proteins.csv
│   └── clock_metadata.json
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

Figures show gen1 when both generations were run. Text files are UTF-8.

## Gotchas

- **You will want to give a stand-in number when the download fails.** Do not. No coefficients, no age.
- **You will want to quote every organ in the table.** Leave out, or clearly mark, any below 50% coverage.
- **You will want to treat NPX near 0 as already scaled data.** That is what Explore NPX looks like, and what
  the clocks expect. An earlier version of this skill warned about it by mistake.
- **You will want to read gen2 without conversion as an age.** With `--no-convert-mortality` 0.5 is a log
  hazard, not half a year.
- **Bladder has no clock** because it has no proteins in the source data.
- **"no numeric protein coefficients"** means a damaged cache file. Delete the file it names and rerun;
  switching `--fold` would quietly use a different model.

## Network and Offline Use

The first run for an organ downloads its coefficient file from `raw.githubusercontent.com` (organAging,
pinned to commit `5147b03`) into `$CLAWBIO_CACHE/proteomics-clock/`, or `~/.cache/clawbio/proteomics-clock/`
when `CLAWBIO_CACHE` is not set. Later runs work offline. If the user already has saved coefficient files
in a folder, look for `<folder>/proteomics-clock/Heart_gen1_fold1.csv` and set `CLAWBIO_CACHE=<folder>`.
Each file is checked against the SHA-256 saved beside it. NPX data are never sent anywhere.

If the coefficients cannot be downloaded the run stops and writes nothing. Say that, and give no number.

## Safety

- **Local-first**: only coefficient files are downloaded.
- **Disclaimer**: every report carries the ClawBio disclaimer. ClawBio is not a medical device.
- **An old organ is not a disease.** Do not tell someone their heart or kidney is failing from a clock. NPX is
  relative and has no clinical cut-off. Symptoms or worry go to a clinician and a clinical test.
- **Licence**: organAging coefficients are free for academic, non-commercial use with attribution. Tell
  commercial users they need a licence from the authors.

## Agent Boundary

The agent picks organs, explains, and passes on warnings. The Python computes. Never edit coefficients or
Gompertz constants, fill a gap from memory, or invent an organ's protein list.

**Chaining partners**: `organ-aging-studio` (why this number), `affinity-proteomics` (group differences),
`methylation-clock` (DNA methylation age of the same people).

## Maintenance

Recheck when organAging publishes new coefficients: change `ORGANAGING_COMMIT`, clear the cache, rerun tests.

## Citations

- [Goeminne et al. 2025](https://doi.org/10.1016/j.cmet.2024.10.005), Cell Metabolism 37(1):205-222: the clocks
- [organAging](https://github.com/ludgergoeminne/organAging): coefficients, README on missing data and scaling
- [Olink normalisation](https://olink.com/faq/data-normalization/): why Explore NPX centres on 0
- [Filbin et al. 2021](https://doi.org/10.1016/J.XCRM.2021.100287): longitudinal COVID-19 example data
