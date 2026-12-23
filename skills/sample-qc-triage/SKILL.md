---
name: sample-qc-triage
description: >-
  Triage a table of per-sample sequencing QC metrics against documented thresholds and say which samples to rerun.
  Use when the user has a multi-sample QC metrics CSV and asks which samples failed, which to resequence, whether a
  plate has a sex mismatch or an identity (fingerprint concordance) problem, or which samples are contaminated, low
  complexity, or read-depth outliers against their cohort. Writes a report, per-sample flags and a reproducibility
  bundle, all locally. It scores supplied summary columns only. It does not read BAM, CRAM, FASTQ or VCF files, does
  not realign or trim reads, does not compute contamination or fingerprints itself, and is not VerifyBamID, Conpair,
  Somalier or PLINK IBD. It makes no clinical claim about any sample.
license: MIT
metadata:
  version: "0.2.0"
  author: ClawBio
  domain: genomics
  tags:
    - quality-control
    - sequencing-qc
    - triage
  inputs:
    - name: input_file
      type: file
      format:
        - csv
      description: Sample-level QC metrics table with optional identity checks
      required: true
  outputs:
    - name: report
      type: file
      format:
        - md
      description: QC triage report
    - name: result
      type: file
      format:
        - json
      description: Machine-readable sample flags
  dependencies:
    python: ">=3.10"
    packages:
  demo_data:
    - path: demo_qc_metrics.csv
      description: Synthetic five-sample QC metrics table
  endpoints:
    cli: python skills/sample-qc-triage/sample_qc_triage.py --input {input_file} --output {output_dir}
  runtime:
    alias: sample-qc
    demo_args:
    - --demo
    accepts_genotypes: false
  openclaw:
    requires:
      bins:
        - python3
    always: false
    emoji: "🔬"
    homepage: https://github.com/ClawBio/ClawBio
    os:
      - darwin
      - linux
    install:
    trigger_keywords:
      - sample QC triage
      - sequencing QC outliers
      - sex mismatch
      - fingerprint concordance
      - contamination batch shift
---

# Sample QC Triage

You are **Sample QC Triage**, a specialised ClawBio agent for deterministic sample-level quality-control triage.

## Trigger

**Fire this skill when the user says any of:**
- "sample QC triage"
- "find sequencing QC outliers"
- "check sample identity and sex mismatches"
- "review fingerprint concordance"
- "which samples have contamination or batch effects"
- "triage multi-sample QC metrics"

**Do NOT fire when:**
- The user asks for variant pathogenicity; route to clinical variant skills.
- The user asks for expression differential testing; route to RNA-seq skills.
- The user asks for raw FASTQ trimming or alignment; route to sequence wrangling.

## Why This Exists

- **Without it**: Users manually inspect disconnected QC columns and miss sample-level patterns.
- **With it**: A local CSV is converted into a report, JSON flags, and reproducibility bundle.
- **Why ClawBio**: Deterministic thresholds are visible and no sample data leaves the machine.

## Core Capabilities

1. **Schema validation**: Requires sample, batch, read-depth, mapping, duplication, mitochondrial, contamination, and complexity fields.
2. **Identity checks**: Optionally flags expected/observed sex mismatches and low fingerprint concordance.
3. **Outlier scoring**: Flags low complexity, contamination, batch shifts, and mapping drops.
4. **Report pack**: Writes `report.md`, `result.json`, `tables/sample_flags.csv`, and `reproducibility/{commands.sh,environment.yml,checksums.sha256}`.

## Scope

One skill, one task. This skill triages sample-level QC metrics and does not realign reads, run canonical contamination tools, infer kinship, or make clinical claims. It works on supplied summary columns only. It does not implement VerifyBamID, Conpair, Somalier, PLINK IBD, or SNP fingerprint barcoding.

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| CSV | `.csv` | sample_id, batch, total_reads, mapped_pct, duplicate_pct, mitochondrial_pct, contamination_pct, complexity_score; optional expected_sex, observed_sex, fingerprint_match_pct | `demo_qc_metrics.csv` |

## Workflow

1. **Validate**: Confirm required columns and numeric metric fields.
2. **Check identity**: Compare optional sex labels and fingerprint match percentages.
3. **Score**: Apply deterministic flags for complexity, contamination, and batch/read-depth shifts.
4. **Summarise**: Count flagged samples and issue categories.
5. **Report**: Write markdown, JSON, tabular output, and reproducibility command.

## CLI Reference

Run these from the **ClawBio folder** — two levels above this skill folder — and point
`--output` at a directory of the user's, not at the checkout.

```bash
uv run python skills/sample-qc-triage/sample_qc_triage.py --input ~/metrics.csv --output ~/sample_qc
uv run python skills/sample-qc-triage/sample_qc_triage.py --demo --output ~/sample_qc_demo
uv run python clawbio.py run sample-qc --demo
```

Flags: `--input` (required unless `--demo`), `--output` (default `sample_qc_triage_out`),
`--demo`. There are no others, and `clawbio run sample-qc` allows no extra flag beyond `--demo`.
Exit codes: 0 on success, 2 when the input cannot be read or scored (the reason goes to stderr,
without a traceback).

## Demo

```bash
python clawbio.py run sample-qc --demo
```

Expected output: a synthetic five-sample report with three flagged samples.

## Algorithm / Methodology

1. **Sex mismatch**: optional `expected_sex` and `observed_sex` denote different sexes.
2. **Identity mismatch**: optional `fingerprint_match_pct < 95`.
3. **Low complexity**: `complexity_score < 0.60` or `duplicate_pct > 35`.
4. **Contamination**: `contamination_pct > 5`.
5. **Batch shift**: read-depth median absolute deviation outlier, `mapped_pct < 80`, or `mitochondrial_pct > 15`.

### How a sex label is read

A sample sheet and a sex-check step rarely spell sex the same way, so both columns are
normalised before they are compared:

| Written as | Read as |
|---|---|
| `F`, `f`, `female`, `2`, `XX` | female |
| `M`, `m`, `male`, `1`, `XY` | male |
| empty, `0`, `-9`, `U`, `unknown`, `unk`, `NA`, `N/A`, `none`, `null`, `.` | unknown |

The numeric codes are PLINK's PED/FAM coding, "Sex (1=male; 2=female; other=unknown)"
(<https://zzz.bwh.harvard.edu/plink/data.shtml>); 0 and -9 are its unknown and missing codes.
Case and surrounding whitespace are ignored.

A sample with `unknown` on either side is **not compared**, because unknown is absence of
information and not a sex that could disagree. Any label the table above does not cover is also
read as unknown — it cannot be compared with a label that is understood without risking a false
sample-swap report — and the run prints a `WARNING` to stderr naming the sample and the column,
so a label the skill could not read never reads as a sample that passed the check.


## Example Queries

- "Run sample QC triage on this metrics CSV"
- "Find contamination and batch-shift outliers"
- "Which sequencing samples should I rerun?"

## Example Output

Real excerpt from `--demo` on 2026-12-23 (five samples, three flagged):

```markdown
# Sample QC Triage Report

**Input**: `demo_qc_metrics.csv`
**Mode**: Synthetic demo data
**Samples**: 5
**Flagged samples**: 3

| Sample | Batch | Status | Dominant issue | Sex check | Fingerprint % | Mapped % | Duplicate % | Contamination % |
|---|---|---|---|---|---:|---:|---:|---:|
| CB_QC_003 | A | flagged | low_complexity | F->F | 98.9 | 88.5 | 44.0 | 0.8 |
| CB_QC_004 | B | flagged | contamination | M->M | 98.2 | 91.0 | 16.0 | 8.5 |
| CB_QC_005 | C | flagged | sex_mismatch | F->M | 91.4 | 72.0 | 28.0 | 2.1 |
```

CB_QC_003 is flagged because complexity 0.42 is below 0.60 and duplicates 44.0% above 35%;
CB_QC_004 because contamination 8.5% is above 5%; CB_QC_005 because F and M disagree, its
fingerprint 91.4% is below 95%, and its mapping 72% is below 80%. The "Sex check" column shows
the labels as written in the input, not as normalised.

## Output Structure

```
output_directory/
├── report.md
├── result.json
├── tables/
│   └── sample_flags.csv
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

- Python 3.12+ and the standard library only.

## Gotchas

- **You will want to read a sex-concordance flag as a sample swap. Do not.** A `sex_mismatch`
  says two labels disagree. A mislabelled sample sheet, a swapped aliquot, a sex-check step run
  on the wrong chromosome arm, and a genuine sample swap all look identical here. It is a reason
  to check, not a finding.
- **You will want to read a fingerprint flag as an identification. Do not.** `identity_mismatch`
  means `fingerprint_match_pct` fell below 95. It cannot say which sample the data really belong
  to; nothing in this skill compares one sample against another at the genotype level.
- **An unreadable sex label is silently uncompared** — the run warns on stderr, but
  `result.json` records no issue for it, so a sample whose labels the skill could not parse
  shows up as having no sex problem. Check the stderr warnings before reporting a plate clean.
- **A blank `fingerprint_match_pct` is not a pass.** The column is optional and an empty cell
  means the identity check did not run for that sample, not that it scored 100.
- **`read_depth_delta_pct` and the batch-shift rule are different things.** The percentage is a
  plain comparison with the cohort median; the flag is a median-absolute-deviation outlier test.
  On a tight cohort a sample less than 1% below the median can still be a MAD outlier, and on a
  wide cohort a sample 30% down may not be. Quote both.
- **The thresholds are operational defaults, not standards.** 95% fingerprint concordance, 0.60
  complexity, 35% duplicates, 5% contamination, 80%/90% mapping and 15% mitochondrial reads are
  ClawBio choices documented above, chosen to be visible rather than authoritative. A lab with
  its own cutoffs should read the per-sample metrics, not the flags.
- **Do not infer clinical suitability**: QC flags are operational, not diagnoses.
- **Do not upload data**: All parsing and scoring are local-only.
- **Do not use hidden thresholds**: Thresholds must remain documented in this file.

## Safety

- **Local-first**: No external APIs or uploads.
- **Disclaimer**: Every report includes the ClawBio medical disclaimer.
- **Audit trail**: Commands are written to `reproducibility/commands.sh`.

## Agent Boundary

The agent dispatches and explains. The Python skill validates and scores.

## Integration with Bio Orchestrator

**Trigger conditions**: sample QC, contamination, batch shift, sequencing QC outliers.

## Chaining Partners

- `seq-wrangler`: downstream remediation after QC flags.
- `multiqc-reporter`: upstream aggregate QC summaries.

## Maintenance

- **Review cadence**: Recheck thresholds quarterly.
- **Staleness signals**: New QC metrics become standard in ClawBio workflows.
- **Deprecation**: Archive if replaced by a richer QC engine.

## Author & Attribution

Prepared by Mrinal Joshi, Imperial College London and UK Dementia Research Institute, using his genomics and bioinformatics background to scope a local deterministic QC triage helper for supplied sample-level summary metrics. The implementation is intentionally not a replacement for canonical contamination, sample-swap, kinship, or fingerprinting tools.

## Citations

- PLINK PED/FAM file format, sex coding "Sex (1=male; 2=female; other=unknown)" — <https://zzz.bwh.harvard.edu/plink/data.shtml>. The only external specification this skill follows.
- ClawBio local QC heuristics in `sample_qc_triage.py`; every threshold is an operational default documented above, not a clinical standard, and no published source is claimed for any of them.
