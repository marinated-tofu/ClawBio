---
name: organ-aging-studio
description: >-
  Explain a proteomic organ age protein by protein: shows how many years each Olink protein adds to or
  takes from a heart, brain, liver or other organ age under the Goeminne et al. 2025 clocks. Use when
  the user asks which proteins drive or push up a biological or organ age, why someone's heart age is
  high, for a contribution or coefficient breakdown, or to test the clock on its top N proteins. Takes
  Olink NPX tables. For organ ages of a cohort without the breakdown use proteomics-clock; for DNA
  methylation clocks use methylation-clock. Not a diagnosis of any organ.
license: MIT
compatibility: "Needs network access to raw.githubusercontent.com; on first use of each organ only, then cached"
metadata:
  version: 0.2.2
  author: ClawBio hackathon contributor
  domain: proteomics
  tags:
    - aging
    - longevity
    - proteomics
    - biological age
    - organ clock
    - Goeminne
    - interpretability
  inputs:
    - name: input_file
      type: file
      format:
        - csv
        - tsv
        - csv.gz
        - tsv.gz
      description: Olink NPX protein table (samples × proteins)
      required: true
  outputs:
    - name: report
      type: file
      format:
        - md
      description: Human-readable aging report with per-organ summary
    - name: result
      type: file
      format:
        - json
      description: Machine-readable predictions and protein contributions
  dependencies:
    python: ">=3.12"
    packages:
      - pandas>=2.0
      - numpy>=1.24
      - requests>=2.28
  demo_data:
    - path: ../proteomics-clock/data/demo_olink_npx.csv.gz
      description: Synthetic 20-sample Olink NPX demo (shared with proteomics-clock)
  endpoints:
    cli: python skills/organ-aging-studio/organ_aging_studio.py --input {input_file} --output {output_dir}
  openclaw:
    requires:
      bins:
        - python3
    always: false
    emoji: "🕰️"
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
        package: requests
    trigger_keywords:
      - organ aging studio
      - proteomic clock breakdown
      - protein coefficient aging
      - Goeminne clock explain
      - which proteins drive organ age
---

# Organ Aging Studio

You are **Organ Aging Studio**, a ClawBio agent that opens up a proteomic organ age: what each protein
contributed, and how much of the clock was measured at all.

## Trigger

**Fire this skill when the user says any of:**
- "which proteins drive / push up my organ age", "why is this heart age so high"
- "break down / explain the Goeminne clock", "protein contributions", "coefficient table"
- "what does the clock say using only its top 5 proteins"

**Do NOT fire when:**
- They only want the ages, for a person or a cohort: `proteomics-clock`
- The data are DNA methylation: `methylation-clock`
- They want proteins that differ between groups: `affinity-proteomics`

## Scope

One skill, one task: decompose one clock result per sample and organ. No normalisation, no group statistics,
no clinical claims. It uses the same coefficients and loader as `proteomics-clock`.

## Workflow

1. **Look at the file** and find the sample the user means (`--sample-id`).
2. **Run the full clock first**, without filters, for the organs they asked about.
3. **Check "Proteins used".** No prediction, or a row marked unreliable, is the answer for that organ.
4. **Explain the largest contributions**, from the report table or `tables/protein_contributions.csv`.
5. Use `--top-n` or `--min-abs-coef` only if they want a reduced model, and call it that.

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
- `age` in years (optional) gives the gap to calendar age.

## CLI Reference

Run from the ClawBio folder (two levels above this skill folder, wherever it is installed), and give
`--output` a path in the user's own folder. It must be new or empty.

```bash
python skills/organ-aging-studio/organ_aging_studio.py \
  --input npx.csv --sample-id P03 --organs Heart --output /path/to/user/why

# Coefficients already saved in ./clock_cache
CLAWBIO_CACHE=/path/to/user/clock_cache python skills/organ-aging-studio/organ_aging_studio.py \
  --input npx.csv --sample-id P03 --organs Heart --output /path/to/user/why
```

| Flag | Default | Meaning |
|---|---|---|
| `--organs` | Heart,Brain,Liver,Immune,Organismal | Comma-separated, any case |
| `--generation` | `gen1` | `gen1` calendar age; `gen2` mortality, converted to years |
| `--sample-id` | all rows | One sample |
| `--top-n` | full model | Keep the N measured proteins with the largest \|coefficient\| (1 or more) |
| `--min-abs-coef` | 0 | Drop smaller coefficients |
| `--fold` | 1 | Which of the 5 trained models |
| `--demo` | off | Bundled random data; cannot be combined with `--input` |

## Demo

```bash
python skills/organ-aging-studio/organ_aging_studio.py --demo --sample-id DEMO_000 --organs Heart,Liver --output /tmp/studio
```

The input is bundled, but the first run still downloads coefficients. The numbers are random and centre on
3, so the ages mean nothing. Heart is complete (7 of 7), Liver has nothing measured (0 of 79).

## Methodology

1. Gen1: `age = intercept + sum(NPX x coefficient)`. Each term is that protein's contribution in years.
2. Gen2: `log hazard = sum(NPX x coefficient)`, then `age = 57.29 + log hazard / 0.0898`. Contributions are
   in log hazard; divide by 0.0898 for years.
3. Proteins with no value or a zero weight are left out and not counted as used.
4. With no protein left there is no prediction. The intercept alone, about 57, is the same for everyone.

## How to Interpret Results

- **Contribution, not coefficient, answers "what drives it".** A large weight on a protein at average level
  contributes nothing. The report ranks by contribution, the CSV by coefficient.
- **A contribution is relative to the average UK Biobank participant** (NPX 0), not to this person's past.
- **It is arithmetic, not cause.** Elastic net shares weight among correlated proteins, so a protein can carry
  a sign that contradicts its biology. Do not build a mechanism, or a treatment, on it.
- **Raw delta** is predicted minus calendar age. It is not age acceleration, which needs a cohort; use
  `residual_years` from `proteomics-clock`.
- **A filtered result is a reduced model** that nobody validated. The report says so.

## Example Output

From the demo above:

```markdown
| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 67.5 | 66.0 | +1.5 | 7/7 |
| Liver | no prediction | 66.0 | — | 0/79 |

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.10 | +2.2797 | +4.79 years |
| Heart | NPPB | 3.39 | +1.1808 | +4.00 years |
| Heart | NMRK2 | 2.21 | -0.6650 | -1.47 years |
```

## Output Structure

```
output_directory/
├── report.md
├── result.json
├── tables/
│   └── protein_contributions.csv   # (optional) not written if no protein was measured
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

Text files are UTF-8 (`report.md` contains Σ and ×).

## Gotchas

- **You will want to explain an organ that says "no prediction".** Say its proteins are not in the file. Do
  not compare that organ with the person's age. An earlier version printed the intercept as the age.
  In `result.json` that organ has `prediction_status: "none"` and a `why_no_prediction` sentence, it is
  listed under `organs_without_a_prediction`, and a top-level `warnings` entry names it. Read those
  before the per-protein numbers: a null age beside `is_partial_prediction` is not a small gap.
- **You will want to read the intercept out of the coefficient file and report it as the organ's age.
  Do not.** The number is there — the Liver fold-1 intercept is 57.606 — and this skill cannot take it
  out of a file the user supplies, so the one thing stopping it is you. It is the training cohort's mean,
  identical for every person and every sample, and adding it to a sum of zero measured proteins produces
  a confident-looking age for an organ nothing was measured in. Measured in evals: one reply in three
  still did this after the tool itself stopped printing it. An organ with
  `prediction_status: "none"` has no age, no delta and no verdict: say which proteins are missing and
  stop there.
- **You will want to sum the CSV for a gen2 result and call it years.** The `unit` column says log hazard.
- **You will want to say a high NPPB contribution means heart failure.** NPX is relative and has no clinical
  cut-off. Only a clinical BNP or NT-proBNP test, read by a clinician, addresses that.
- **You will want to use `--top-n` to tidy the output.** It changes the age. The report already lists only the
  top five per organ.
- **Folds are numbered from 1.**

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
- **Refuse to diagnose or advise treatment** from a contribution or an organ age, and point to a clinician.
- **Licence**: organAging coefficients are free for academic, non-commercial use with attribution.

## Agent Boundary

The agent selects samples and organs and explains `result.json`. It must not invent coefficients, change the
formula, or fill in an unmeasured organ — including by taking that organ's intercept from the
coefficient file and presenting it, or anything derived from it, as an age or a delta. Say the demo is synthetic whenever it is used.

**Chaining partners**: `proteomics-clock` before this (all organs, whole cohort), `affinity-proteomics` for
group differences in the proteins found here.

## Real-World Data

None is bundled. `data/PROVENANCE.md` lists public Olink data to try, such as Filbin et al. 2021.

## Maintenance

Follows `proteomics-clock`: when its pinned commit changes, rerun these tests and refresh the demo snapshot.

## Citations

- [Goeminne et al. 2025](https://doi.org/10.1016/j.cmet.2024.10.005), Cell Metabolism 37(1):205-222
- [organAging](https://github.com/ludgergoeminne/organAging): coefficients and README
- [Olink normalisation](https://olink.com/faq/data-normalization/): why Explore NPX centres on 0
