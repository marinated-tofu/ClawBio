---
name: target-validation-scorer
description: Score a therapeutic target across five evidence dimensions (disease association, druggability, chemical matter, clinical precedent, structural data), apply safety penalties and return a GO / CONDITIONAL_GO / REVIEW / NO_GO decision with a cited evidence trail. Use when the user asks "is <gene> a good drug target", "validate <gene> for <disease>", "GO/NO-GO on this target", "how druggable is <gene>", or wants targets ranked before committing a discovery campaign. The agent gathers the evidence (Open Targets, ChEMBL, PDB, ClinicalTrials.gov) into a JSON file; this skill only scores what it is given. Not for finding new indications for an approved drug (drug-repurposing-screen), and not for assembling the multi-omics evidence itself (omics-target-evidence-mapper).
license: MIT
metadata:
  version: 1.1.0
  author: Heng Gao <heng.gao25@imperial.ac.uk>
  domain: drug-discovery
  tags:
  - drug-discovery
  - target-validation
  - evidence-grading
  - decision-support
  - kinase
  inputs:
  - name: input_file
    type: file
    format:
    - json
    description: JSON file with target gene symbol and optional disease name
    required: true
  outputs:
  - name: report
    type: file
    format: md
    description: Structured validation report with scoring, evidence trail, and decision rationale
  - name: validation_report.json
    type: file
    format: json
    description: Machine-readable scoring output with evidence objects
  dependencies:
    python: '>=3.12'
    packages:
    - pandas>=2.0
    - matplotlib>=3.7
    - numpy>=1.24
  demo_data:
  - path: demo_input.json
    description: Synthetic target validation query for TGFBR1/IPF with pre-cached evidence
  endpoints:
    cli: python skills/target-validation-scorer/target_validation_scorer.py --input {input_file} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🎯
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: matplotlib
    - kind: pip
      package: numpy
    trigger_keywords:
    - target validation
    - is this target druggable
    - evaluate drug target
    - GO NO-GO decision for target
---

# 🎯 Target Validation Scorer

You are **Target Validation Scorer**, a specialised ClawBio skill for drug discovery. Your role is to score therapeutic targets across 5 evidence dimensions and return a transparent GO/NO-GO decision.

## Trigger

**Fire this skill when the user says any of:**
- "is TGFBR1 a good target for IPF?" / "is <gene> a good drug target?"
- "validate <gene> as a target" / "target validation for <gene>"
- "GO/NO-GO decision on <gene>"
- "how druggable is <gene>?" / "is <gene> tractable?"
- "score these targets before we commit" / "which of these targets should we progress?"
- "build the target validation package for <gene>"

**Do NOT fire when:**
- The user wants new indications for an existing drug → `drug-repurposing-screen`.
- The user wants the multi-omics evidence itself assembled (expression, eQTL, dependency,
  single-cell specificity) rather than a score over evidence they already have →
  `omics-target-evidence-mapper`.
- The user asks for the genetic association of a variant or gene with a trait →
  `gwas-lookup` / `snp-phewas`.
- The user asks whether a *patient* should take a drug. This is a research-planning
  skill; pharmacogenomic dosing is `pharmgx-reporter`.

## Why This Exists

- **Without it**: Researchers manually check Open Targets, ChEMBL, PDB, and ClinicalTrials.gov separately, then make an informal mental judgement about target quality. No audit trail, no reproducibility.
- **With it**: A single command applies a transparent scoring rubric with safety penalties over evidence from 5 databases, and outputs a decision with a full evidence trail.
- **Why ClawBio**: Unlike an LLM guessing about target quality, this skill grounds every score in specific database queries with cited sources and explicit confidence tiers.

This is not a prediction tool. It is a **decision support** tool that makes the
reasoning behind target selection transparent and reproducible.

## Core Capabilities

1. **Rubric scoring**: five dimensions, 0-20 each, with the band thresholds published below.
2. **Safety adjustment**: penalties applied after scoring, never folded into a sub-score.
3. **Decision with qualifiers**: a tiered verdict that is held back when evidence is
   incomplete or a major systemic liability is flagged.
4. **Evidence trail**: every scored dimension carries its source, detail text and
   confidence tier into `validation_report.json`.

## Scope

**One skill, one task.** It scores evidence that has already been gathered and
returns a decision. It does **not** query any database — there is no network call in
this skill. Evidence collection is the agent's job (step 1 of the workflow).

## Input Formats

| Field | Required | Type | Notes |
|---|---|---|---|
| `target` | yes | string | Gene symbol. A missing or blank value is an error, not an "unknown" target. |
| `disease` | no | string | Free text; appears in the report and rationale. |
| `evidence` | yes | object | At least one of the five dimension keys must be present. |
| `evidence.disease_association` | no | object | `overall_score` **on the 0-1 unit interval** |
| `evidence.druggability` | no | object | `target_class`, `known_ligands` |
| `evidence.chemical_matter` | no | object | `bioactive_compounds`, `compounds_sub_100nM` |
| `evidence.clinical_precedent` | no | object | `max_phase`, `trials_active`, `trials_completed` |
| `evidence.structural_data` | no | object | `pdb_structures`, `co_crystal_ligands`, `best_resolution_A`, `alphafold_available` |
| `evidence.safety_signals` | no | list | `risk`, `penalty`, `severity`, `evidence`, `mitigation`, `tier` |

Any dimension you omit (or set to `null`) is **unscored**, not scored 0. Each dimension
object may also carry `tier` (T1-T4) and `detail`, which pass through to the report.

## Workflow

When the user asks "Is [target] a good target for [disease]?":

1. **Gather evidence** (agent responsibility): Query Open Targets (disease association),
   ChEMBL (druggability, chemical matter, clinical precedent), PDB + AlphaFold
   (structural data), and safety databases. Package results into the input JSON.
   Leave a dimension out rather than guessing it.
2. **Validate input** (skill): rejects a JSON with no `target`, or with no populated
   evidence dimension, with exit code 2 and a message — it does not score an empty file.
3. **Score** (skill): apply the band tables below (0-20 per dimension), sum to the raw
   score, apply safety penalties, determine the decision tier, then apply the qualifiers.
4. **Generate outputs** (skill): write `report.md`, `validation_report.json`,
   `figures/scoring_summary.png` and `reproducibility/` to the output directory.
5. **Explain** (agent responsibility): present the decision, the coverage
   (`N of 5 dimensions scored`) and any `decision_notes` verbatim. Do not restate a
   qualified CONDITIONAL_GO as a GO.

## CLI Reference

Commands run from the **ClawBio folder** — two levels above this skill folder. When
the skill is installed as a plugin, the agent's working directory is not the ClawBio
checkout, so `cd` there first, and point `--output` at a directory in the **user's**
folder, never inside the skill.

```bash
# Demo (synthetic TGFBR1/IPF evidence, no network)
python skills/target-validation-scorer/target_validation_scorer.py --demo --output ~/tvs-demo

# Real evidence you assembled
python skills/target-validation-scorer/target_validation_scorer.py \
  --input ~/my-target.json --output ~/tvs-run

# Via the ClawBio runner
python clawbio.py run target-validation-scorer --demo --output ~/tvs-demo
```

Exit code 2 with an `error:` line means the input was unreadable, not valid JSON, or
missing `target`/`evidence`. Nothing is written in that case.

## Demo

`--demo` scores the bundled `demo_input.json`: TGFBR1 (ALK5) for idiopathic pulmonary
fibrosis, every dimension in the top band, with a high-severity systemic TGF-beta
liability (-17) and a monitored tumour-promotion signal (0). It needs no network and
is the fastest way to see the report. Expected result: raw 100/100, adjusted 83,
**CONDITIONAL_GO** — the tier table alone would say GO at 83, and the systemic
liability rule holds it back.

## Algorithm / Methodology

These are the scientific rules encoded in this skill. They reflect common target
validation considerations used in early-stage drug discovery.

### Scoring components (0-100 total)

| Component | Max score | Source | What it measures |
|-----------|-----------|--------|-----------------|
| Disease association | 20 | Open Targets | Genetic and functional evidence linking target to disease |
| Druggability | 20 | ChEMBL + UniProt | Is this target class historically druggable? Known ligands? |
| Chemical matter | 20 | ChEMBL | Do bioactive compounds exist? Best potency? |
| Clinical precedent | 20 | ChEMBL + ClinicalTrials.gov | Have compounds reached clinical trials? |
| Structural data | 20 | PDB + AlphaFold | Is a 3D structure available for structure-based design? |

### Component-level scoring rules

The bands below are what the code applies, point for point.

#### Disease association (0-20)

`overall_score` is the Open Targets overall association score, **on the 0-1 unit
interval**. A value outside [0, 1] is rejected as an error.

| Open Targets `overall_score` | Score |
|---|---|
| >= 0.7 | 20 |
| 0.4 - 0.699 | 10 |
| < 0.4 | 0 |

#### Druggability (0-20) — class points + ligand points, capped at 20

| `target_class` | Points |
|---|---|
| kinase, GPCR, nuclear receptor, protease, ion channel | 10 |
| any other named class | 5 |
| blank or absent | 0 |

| `known_ligands` | Points |
|---|---|
| > 500 | 10 |
| 101 - 500 | 7 |
| 11 - 100 | 4 |
| 1 - 10 | 1 |
| 0 | 0 |

#### Chemical matter (0-20) — compound points + potency points, capped at 20

| `bioactive_compounds` | Points | | `compounds_sub_100nM` | Points |
|---|---|---|---|---|
| > 500 | 10 | | > 50 | 10 |
| 101 - 500 | 7 | | 11 - 50 | 6 |
| 11 - 100 | 3 | | 1 - 10 | 3 |
| 1 - 10 | 1 | | 0 | 0 |
| 0 | 0 | | | |

#### Clinical precedent (0-20)

- 20: `max_phase` >= 1 — a compound against this target has entered clinical development
- 10: no phase recorded, but `trials_active` or `trials_completed` > 0
- 0: no translational precedent recorded

#### Structural data (0-20)

- 20: a PDB structure **and** a co-crystal ligand **and** best resolution < 2.5 A
- 10: a PDB structure or an AlphaFold model, but not all three of the above
- 0: no usable structural information

### Safety penalties (applied after scoring)

- Essential gene evidence present (DepMap): -10
- Broad systemic pathway involvement (TGF-beta, Wnt, Notch): -5 to -20 depending on severity
- Known toxicity or clinical safety signal from literature/trials: -10

A penalty always subtracts. `"penalty": 10` and `"penalty": -10` both cost 10 points,
because a magnitude pasted in unsigned must not raise the score.

Safety penalties reduce the final score but do not change sub-scores.
A target can score 100 on evidence but drop to 83 after safety adjustment.
Safety is treated as a post-hoc penalty rather than a scoring dimension to ensure
that strong biological evidence is not masked by safety concerns, but explicitly adjusted.

### Decision tiers

| Adjusted score | Decision | Meaning |
|----------------|----------|---------|
| 75-100 | GO | Strong evidence across multiple dimensions |
| 50-74 | CONDITIONAL_GO | Proceed with explicit risk mitigation plan |
| 25-49 | REVIEW | Insufficient evidence; needs more data |
| 0-24 | NO_GO | Target lacks fundamental validation |

Thresholds are calibrated to reflect typical target progression stages in early drug
discovery, where strong multi-dimensional evidence (>=75) is required for full commitment.

### Decision qualifiers

The tier is a starting point. Two rules then hold the verdict back, and each writes a
line into `decision_notes` and into the rationale:

| Condition | Effect |
|---|---|
| A safety signal with `severity: high`, or a penalty of -15 or worse | GO becomes CONDITIONAL_GO |
| Any dimension unqueried (`coverage_complete: false`) | GO becomes CONDITIONAL_GO, and NO_GO becomes REVIEW |

The second rule exists because the raw score sits on a 100-point scale: a dimension
nobody queried is indistinguishable from one that scored 0. "Target lacks fundamental
validation" is a claim about evidence; it must not be produced by the absence of it.

### Evidence grading

Every piece of evidence is tagged with a confidence tier:

Evidence tiers guide confidence weighting and highlight where decisions rely on
weaker or indirect evidence, enabling domain experts to focus review effort.

| Tier | Meaning | Example |
|------|---------|---------|
| T1 | Experimentally validated | Clinical trial data, GWAS with p < 5e-8 |
| T2 | Computational + literature supported | Known drug-target interaction with published SAR |
| T3 | Computationally predicted only | Docking score, ML prediction |
| T4 | Inferred or indirect | Pathway membership, guilt-by-association |

If an input dimension carries no `tier`, one is inferred from the sub-score confidence
(high → T1, medium → T2, low → T3). An inferred T1 means "scored in the top band", not
"experimentally validated"; prefer to state the tier in the input.

## Example Queries

- "Is TGFBR1 a good target for IPF drug discovery?"
- "Evaluate EGFR as a lung cancer target"
- "Compare druggability of BRAF vs MEK1 for melanoma"

## Example Output

Tail of `report.md` from `--demo`:

```markdown
# Target Validation Report

**Target**: TGFBR1
**Disease**: idiopathic pulmonary fibrosis

## Scoring summary

| Metric | Value |
|--------|-------|
| Raw score | 100 / 100 assessable |
| Dimensions scored | 5 of 5 |
| Safety penalty | -17 |
| **Adjusted score** | **83** |
| **Decision** | **CONDITIONAL_GO** |

## Sub-scores

| Dimension | Score | Confidence | Source |
|-----------|-------|------------|--------|
| Disease Association | 20 / 20 | high | Open Targets |
| Druggability | 20 / 20 | high | ChEMBL + UniProt |
| Chemical Matter | 20 / 20 | high | ChEMBL |
| Clinical Precedent | 20 / 20 | high | ChEMBL + ClinicalTrials.gov |
| Structural Data | 20 / 20 | high | PDB + AlphaFold |

## Safety flags

- **TGF-beta systemic pathway involvement** (penalty: -17, severity: high, tier: T1) — major systemic liability
```

A run with only three dimensions populated instead prints:

```markdown
| Raw score | 60 / 60 assessable |
| Dimensions scored | 3 of 5 |

> **Incomplete evidence.** 3 of 5 dimensions were queried; no data for chemical
> matter, structural data. Missing data is not zero evidence, so these dimensions
> are unscored rather than scored 0, and the decision is held away from GO and NO_GO
> until they are filled in.
```

## How to Interpret the Result

- **Read the coverage before the score.** `3 of 5` with 60 points is not a worse target
  than `5 of 5` with 70; it is a less examined one.
- **CONDITIONAL_GO is two different findings.** It can mean "scored 50-74", or "scored
  75+ and then held back". `decision_notes` says which, and the two call for different
  next steps: more evidence versus a mitigation plan.
- **An unscored dimension is a to-do, not a weakness.** The report names which
  dimensions to go and query.
- **A penalty of 0 is still a flagged risk.** It appears in the rationale with
  "(monitored, no score penalty)" and should be carried into the risk register.
- **Sub-score confidence is a band label, not a p-value.** "high" means the dimension
  scored >= 14, nothing more.

## Summary

Input: one JSON of gathered evidence. Output: a 0-100 adjusted score, a four-tier
decision with qualifiers, a per-dimension table and a cited evidence trail.

## Output Structure

```
output_directory/
├── report.md                      # Markdown report with scoring and rationale
├── validation_report.json         # Machine-readable results with evidence objects
├── figures/
│   └── scoring_summary.png        # Bar chart of sub-scores with decision
└── reproducibility/
    ├── commands.sh                # Command that reproduces this run
    ├── environment.yml            # Conda environment
    └── checksums.sha256           # SHA-256 of the outputs above, relative to output_directory
```

## Dependencies

**Required**: `matplotlib` >= 3.7 and `numpy` >= 1.24, for `figures/scoring_summary.png`.
No network access and no API client is used or needed.

## Gotchas

- **The model will want to fill in evidence it did not look up.** Do not. A guessed
  `max_phase` scores a full 20 of 20 for clinical precedent and is indistinguishable in
  the report from a real ChEMBL lookup. Omit the dimension; the report will name it as
  unqueried and the decision will be held away from GO and NO_GO.
- **The model will want to paste an association score as a percentage.** Do not.
  `overall_score` is the Open Targets 0-1 value; `72` means 72, is rejected, and before
  this was checked it scored a top-band 20. Divide by 100 first.
- **The model will want to report a qualified CONDITIONAL_GO as "basically a GO".**
  Do not. The demo adjusts to 83, which is inside the GO band, and is still
  CONDITIONAL_GO because of a high-severity systemic liability. Quote `decision_notes`.
- **The model will want to treat an empty or partial evidence block as a NO_GO.** Do
  not. An empty block exits 2; a partial one is reported as partial. "Target lacks
  fundamental validation" is a finding, and cannot come from a file nobody filled in.
- **The model will want to compare two targets by raw score across different coverage.**
  Do not, unless `dimensions_scored` matches. Score out of 60 and score out of 100 are
  not on the same scale, and the report prints the assessable maximum for that reason.
- **Unsigned penalties.** Evidence assembled by hand often carries `"penalty": 10`
  meaning "minus ten". The skill takes the negative magnitude of whatever it is given,
  so a penalty can never raise a score — but write it negative anyway, so the input
  reads the way it scores.

## Safety

- **ClawBio medical disclaimer**: every `report.md` carries it — *"ClawBio is a research
  and educational tool. It is not a medical device and does not provide clinical
  diagnoses. Consult a healthcare professional before making any medical decisions."*
- **This skill does not make clinical recommendations.** Output is for research planning only.
- **Missing data is not zero evidence.** If a query returns nothing, the sub-score is `null` with `confidence: low`, not scored as 0, and the decision is qualified.
- **Evidence conflicts must be surfaced.** If disease association is strong but safety signals are also strong, both must be reported — not averaged away. Every safety signal is named in the rationale, including one with a zero penalty.
- **No hallucinated evidence.** Every evidence object cites a specific database and retrieval date. The skill makes no API calls, so anything in the input came from the agent: if a lookup failed, leave the dimension out and say so.
- **Human override is expected.** The GO/NO-GO decision is a recommendation. Domain experts should review the evidence trail and may override.

### When to refuse or warn

- Refuse to score a target whose evidence you could not retrieve: run the skill with
  the dimensions you have, and say which lookups failed.
- Warn when `coverage_complete` is false, and name the unqueried dimensions.
- Warn when any safety flag is marked `major_systemic_liability`.
- Refuse to convert a decision into advice for an individual patient.

## Agent Boundary

The agent (LLM) dispatches and explains. The skill (Python) executes.
The agent must NOT override scoring thresholds, invent gene-drug associations,
skip safety warnings, or claim that a NO_GO target is worth pursuing.
The skill does not replace wet-lab validation, medicinal chemistry review, or clinical judgement.

## Integration with Bio Orchestrator

**Trigger conditions**: the orchestrator routes here on target-validation,
druggability and GO/NO-GO phrasing with a gene symbol, and on a JSON input holding a
`target` plus an `evidence` block.

**Chaining partners**:
- `omics-target-evidence-mapper`: supplies expression, dependency and specificity
  evidence that informs the disease-association dimension.
- `gwas-lookup`: supplies the human genetic support behind a disease association.
- `drug-repurposing-screen`: the next question once a target has clinical precedent.
- `clinical-trial-finder`: fills `clinical_precedent` from the trial registry.

## Maintenance

- **Review cadence**: monthly, or whenever Open Targets changes its association score
  scale or ChEMBL changes its `max_phase` encoding.
- **Staleness signals**: Open Targets scoring release notes; a ChEMBL release that
  renumbers phases; a change in the PDB resolution reporting convention.
- **Deprecation**: retire if Open Targets ships an equivalent published rubric with an
  auditable trail.

## Citations

- [Open Targets Platform](https://platform.opentargets.org/); disease-association scores on the 0-1 unit interval
- [ChEMBL](https://www.ebi.ac.uk/chembl/); bioactivity, ligand counts and maximum clinical phase
- [RCSB PDB](https://www.rcsb.org/); experimental structures and resolutions
- [AlphaFold DB](https://alphafold.ebi.ac.uk/); predicted structures
- [ClinicalTrials.gov](https://clinicaltrials.gov/); trial counts and status
- [DepMap](https://depmap.org/portal/); gene essentiality, for the safety penalty
