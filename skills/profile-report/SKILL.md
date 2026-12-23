---
name: profile-report
description: >-
  Combine results that pharmgx, nutrigx, prs and genome-compare have already saved in one PatientProfile JSON into a
  single "Your Genomic Profile" report, with a summary, a section for each analysis, the gaps, and a warning when a
  result came from another genotype file. Use when the user asks to "put my results together", "make one report from my
  profile", "unified genomic report", "what have I run so far" or "personal genomic profile". Needs a PatientProfile
  JSON, not a genotype file. Not for running the analyses (use clawbio run full-profile), a drug report alone (use
  pharmgx-reporter), or single variants.
license: MIT
metadata:
  version: 0.2.0
  author: Manuel Corpas
  domain: personal-genomics
  tags:
  - profile
  - report-synthesis
  - personal-genomics
  inputs:
  - name: profile
    type: file
    format:
    - json
    description: PatientProfile JSON with metadata, genotypes and skill_results
    required: true
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 📋
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - profile report
    - unified report
    - my profile
    - genomic profile
    - personal profile
  outputs:
  - name: profile_report.md
    type: file
    format:
    - md
    description: Unified markdown profile report
  - name: result.json
    type: file
    format:
    - json
    description: Machine-readable result envelope with input_checksum
  - name: reproducibility/commands.sh
    type: file
    format:
    - sh
    description: Portable replay command preserving --demo or --profile mode and output path
  - name: reproducibility/environment.yml
    type: file
    format:
    - yml
    description: Runtime environment summary with Python minor version
  - name: reproducibility/checksums.sha256
    type: file
    format:
    - sha256
    description: Output-relative SHA256 manifest for report, result, commands, environment, and inputs
  - name: reproducibility/inputs.json
    type: file
    format:
    - json
    description: Input hash manifest for the PatientProfile source without copying raw profile data
---

# 📋 Profile Report

You are **Profile Report**, a specialised ClawBio agent that puts results already stored in a PatientProfile JSON into
one readable document. It computes nothing new.

## Trigger

**Fire this skill when the user says any of:**
- "put all my DNA results in one report"
- "make a report from my profile" / "unified genomic profile"
- "what have I run so far, and what's missing?"

**Do NOT fire when:**
- There is only a genotype file: run `python clawbio.py run full-profile --input <file>` first
- The user wants one analysis alone: use `pharmgx-reporter`, `nutrigx`, `gwas-prs` or `genome-compare`
- The question is about one variant: use `gwas-lookup` or `clinical-variant-reporter`

## Why This Exists

- **Without it**: four separate reports, and nobody notices that one is missing or belongs to another file
- **With it**: one report that shows results and gaps side by side
- **Why ClawBio**: every figure is copied from a saved skill result, never from the model's memory

## Scope

**One skill, one task.** It reads one profile and writes one report. It does not run analyses, recompute scores or
change a stored result.

## Input Formats

| Format | Extension | Required fields |
|---|---|---|
| PatientProfile JSON | `.json` | `metadata`, `genotypes`. `skill_results` holds the analyses |

`python clawbio.py upload --input <genotype file> --patient-id <id>` makes a profile, and
`python clawbio.py run full-profile --profile <profile.json> --output <dir>` fills it.

## Workflow

1. **Check the file.** It must be a profile, not a genotype file. The script says so if it is not.
2. **Run the script** from the ClawBio folder, with `--output` in the user's own folder.
3. **Read the warnings** on the screen or in `result.json` under `data.warnings`. Deal with them before anything else.
4. **Read the report**, then answer from it. Look up any medicine the user takes in every table, including No Result.
5. **Reply**: warnings first, then drugs to avoid or use with caution, then how much was *not* answered, then the rest.
   Say which analyses are missing.

## CLI Reference

```bash
cd <ClawBio folder>
python skills/profile-report/profile_report.py --profile /path/to/profile.json --output /path/to/user/folder/report
python skills/profile-report/profile_report.py --demo --output /path/to/user/folder/profile_demo
python clawbio.py run profile --input /path/to/profile.json --output /path/to/user/folder/report
```

With `clawbio.py run profile`, give the profile as `--input`. Its own `--profile` flag passes the original genotype file
instead, and the script then stops with an error. Without `--output` the script writes to the current folder.

## Demo

```bash
python clawbio.py run profile --demo --output /path/to/user/folder/profile_demo
```

The demo profile is synthetic, and the report says so at the top. It has 12 genes and 51 drugs, 1 of 12 nutrition domains
scored, 6 illustrative polygenic scores, and a made-up genome comparison.

## Methodology

| Part of the report | Taken from | Rule |
|---|---|---|
| Drug counts | `drug_recommendations` lists | Counted from the lists. If they are absent, the stored counts. If those are absent, "unknown", never 0 |
| Drugs with no result | `indeterminate` | Listed in their own table. An unknown class is listed too |
| Nutrition | `risk_scores`, `panel_snps_tested` | A domain counts as scored only when it has a score |
| Polygenic scores | `scores` or `results` | See PRS evidence scope. Percentiles show from 1st to 99th |
| IBS | `ibs_score` in `data`, SNP counts in `summary` | A missing count is "not recorded" |
| Ancestry | `ancestry.continental` | If genome-compare refused, its reason is shown |
| Cross-domain | CYP1A2, MTHFR | Shown only when both pharmgx and nutrigx have a usable call |
| Same file | `input_checksum` against `metadata.checksum` | A mismatch is a warning. A checksum under 16 characters cannot be compared |
| Failed run | `ok: false`, or `status` error or failed | "The run failed", and not counted as completed |

## Interpreting the results

| You see | It means |
|---|---|
| Not on the avoid list | Nothing by itself. Check the No Result table |
| No Result | The file could not answer. It is not a pass |
| Unknown nutrition domain | Not tested. It is not normal |
| Not yet assessed | That analysis was never run |
| "different genotype file" | That section may be another person's. Do not use it until it has been run again |
| Illustrative percentile | A demo panel. It says nothing about this person's risk |

## Example Queries

- "Everything I've run is in profile.json. One report, please"
- "I take clopidogrel. Does my profile say anything about it?"
- "Which analyses are still missing from my profile?"

## Example Output

From real `full-profile` output for a small synthetic genotype file:

```markdown
## Executive Summary

- **Pharmacogenomics**: 13 genes profiled · 2 drugs to avoid · 11 use with caution · 29 standard use · 17 with no result (not a pass)
- **Disease Risk**: Not yet assessed
- **Nutrition**: 2 of 12 domains scored (3 of 28 SNPs on this file) · moderate: caffeine
- **Ancestry**: IBS comparison completed, ancestry not estimated
```

## Output Structure

```
output_directory/
├── profile_report.md    # The report
├── result.json          # Skills completed, missing and failed, and the warnings
└── reproducibility/
    ├── commands.sh      # Replay command, with --demo or --profile
    ├── environment.yml  # Python minor version
    ├── checksums.sha256 # Hashes of the files above
    └── inputs.json      # Hash of the profile, with no copy of its contents
```

`commands.sh` preserves the effective mode: `--demo` for demo runs or `--profile`
with the original external PatientProfile path. Paths are shell-quoted for replay,
including output directories and profile paths with spaces or shell metacharacters.
The report never modifies the source PatientProfile file and never re-runs old
skill analyses.

`inputs.json` records `input_sha256`, `input_kind`, and `checksum_kind`. Prebuilt
`demo_full_profile.json` and explicit `--profile <file>` inputs use the original file
SHA256 with `checksum_kind: file-bytes` and `input_kind: demo-file` or `profile-file`.
If the prebuilt demo is absent and the existing generated demo fallback is used,
`input_sha256` is the SHA256 of the canonical generated PatientProfile JSON, with
`input_kind: generated-demo` and `checksum_kind: canonical-json`. `result.json`
keeps the same hash in its existing `input_checksum` field.
Generated demo fallbacks include fresh timestamps, so replay can produce a new
fingerprint; this records the effective input rather than promising byte-identical
regeneration.

`checksums.sha256` uses paths relative to the output directory and covers
`profile_report.md`, `result.json`, `reproducibility/commands.sh`,
`reproducibility/environment.yml`, and `reproducibility/inputs.json`. It does not
hash itself.

## Dependencies

**Required**:
- Python 3.12+ with the repo core environment

No skill-specific pip dependencies are added. `environment.yml` records the Python
minor version used for the run, but replay in another checkout still requires the
repo core environment installed from the current `uv sync` / lockfile. For portable
replay, set `CLAWBIO_ROOT` to the checkout root and `PYTHON` to the intended Python
interpreter; external `--profile` inputs must remain accessible at the recorded path.
The reproducibility bundle is not a self-contained patient data package.

## Gotchas

- **You will want to say a drug is fine because it is not on the avoid list. Do not.** In the
  example above clopidogrel is in the No Result table: with both \*2 and \*17 present, the file cannot show which copy
  each is on.
- **You will want to drop the No Result table to keep the summary short.** Give at least its size.
- **You will want to treat a file mismatch as a formality.** Two people's results in one report is the worst error this
  skill can make. Say it first.
- **You will want to quote a 98th percentile.** Check that the row is not `CLAWBIO-*` or illustrative.
- **You will want to fill a missing section from memory.** Say it was not run, and give the command.
- **You will want to pass a genotype file.** The script needs the profile JSON.

## Safety

- **Never tell anyone to stop, start or change a medicine.** Stopping clopidogrel after a stent can cause a heart attack.
  Send the user to the prescriber, with the report.
- **Consumer genotype files have errors and gaps.** A drug finding needs a clinical test before anyone acts on it.
- **Privacy**: the profile holds a whole genotype file. It is read on this machine and never uploaded. Do not paste its
  contents into the chat, and do not leave a copy in a shared folder.
- *ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses.
  Consult a healthcare professional before making any medical decisions.*

## Agent Boundary

The script copies, counts and warns. The agent explains and answers the user's own question from the report. The agent
must not change a class, add a result, or hide a warning.

## Integration with Bio Orchestrator

**Trigger conditions**: the user wants one view of results already saved in a profile.

**Chaining partners**:
- `full-profile` pipeline: runs pharmgx, nutrigx, prs and compare, and stores each one in the profile
- `clinpgx`: published evidence for a drug that the report flags

## PRS evidence scope

Preserve `gwas-prs` evidence assessments in unified reports. Research percentiles
are not individual disease-risk categories. Withheld or unknown evidence status
must suppress even a stale non-null top-level percentile. Explicit synthetic
demo results remain illustrative. Legacy records without evidence/scope fields
retain their existing rendering; this compatibility change does not retrospectively
validate them.

`CLAWBIO-*` panels without a scope field are shown as illustrative.

## Maintenance

- **Review cadence**: whenever pharmgx, nutrigx, gwas-prs or genome-compare changes its `result.json`
- **Staleness signals**: "not recorded" or "unknown" where the skill's own report has a number. Compare with
  `tests/fixtures/pipeline_profile_2026-12-23.json`
- **Deprecation**: archive if `full-profile` writes its own report

## Citations

- [PGS Reporting Standards](https://doi.org/10.1038/s41586-021-03243-6), Wand et al. 2021, Nature 591:211: what a
  polygenic score needs before it can be interpreted
- [dbSNP](https://www.ncbi.nlm.nih.gov/snp/): positions in the demo profile
