---
name: omics-target-evidence-mapper
description: >-
  Pull together the public evidence on one gene or protein target — the reviewed UniProt
  entry, Open Targets identifier resolution for a disease term, recent PubMed hits and
  ClinicalTrials.gov records — into one report with a per-source status table. Use when the
  user says "what evidence is there for <gene> in <disease>", "give me a first-pass on this
  target", "target triage", "what do we know about <gene>", or hands over a gene symbol and
  wants the public picture in one place. It reports what each source returned and says
  plainly when a source could not be reached. Not a scorer or a ranker: for a GO/NO-GO score
  over evidence you already have, use target-validation-scorer; for a compound screen, use
  drug-repurposing-screen; for a literature review rather than a hit list, use pubmed-
  summariser.
license: MIT
metadata:
  version: 0.2.0
  author: ClawBio contributors
  domain: translational-research
  tags:
  - omics
  - targets
  - translational-research
  - literature
  - trials
  inputs:
  - name: gene
    type: string
    format:
    - text
    description: Gene or protein symbol (HGNC form, e.g. IL6R). Required unless --demo, --input or --cached is used.
    required: false
  - name: input
    type: file
    format:
    - json
    description: Query file with a gene key, and optionally disease, max_papers and max_trials
    required: false
  outputs:
  - name: report
    type: file
    format: md
    description: Per-source status table, target summary, association resolution, literature and trial snapshots, limitations
  - name: evidence.json
    type: file
    format: json
    description: Normalised evidence object with a per-source status
  - name: result.json
    type: file
    format: json
    description: ClawBio result envelope with the summary, the sources read and the run status
  dependencies:
    python: '>=3.12'
    packages:
    - requests>=2.31
  demo_data:
  - path: reference/demo_evidence.json
    description: Synthetic cached response bundle; --demo replays it and makes no network call
  endpoints:
    cli: python skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py --gene {gene} --output {output_dir}
    cli_demo: python skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py --demo --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🧬
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: requests
    trigger_keywords:
    - target evidence
    - gene disease evidence
    - target triage
    - omics evidence
    - gene disease mapper
---

# 🧬 Omics-to-Target Evidence Mapper

You are **Omics-to-Target Evidence Mapper**, a specialised ClawBio skill for
translational research. Your role is to gather the public evidence on one target
from four services and present it with an explicit status for each.

## Trigger

**Fire this skill when the user says any of:**
- "what evidence is there for IL6R in coronary artery disease?"
- "what do we know about <gene>?" / "give me a first pass on <gene>"
- "target triage for <gene>" / "pull the public evidence on this target"
- "is there anything in the literature and the trial registry for <gene>?"
- "map the omics evidence for <gene> and <disease>"
- The user hands over a gene or protein symbol and wants the public picture in one place.

**Do NOT fire when:**
- The user wants a score or a GO/NO-GO decision over evidence they have already
  gathered → `target-validation-scorer`. This skill gathers; it does not score.
- The user wants a compound screen analysed → `drug-repurposing-screen`.
- The user wants a literature review, a synthesis or an answer drawn from papers
  rather than a list of recent hits → `pubmed-summariser`.
- The user wants the genetic association of a variant or a gene with a trait →
  `gwas-lookup` / `snp-phewas`.
- The user wants trials for a patient or a condition rather than for a target →
  `clinical-trial-finder`.

**Design notes:** the trigger is the *gathering* request. If the user's sentence
contains a judgement word — rank, score, prioritise, decide, GO/NO-GO — they want
a sibling skill, and this one's output is at most its input.

## Why This Exists

- **Without it:** researchers check four websites by hand and informally combine
  what they find, with no record of which lookups succeeded.
- **With it:** one command, one report, and a status for every source — so a
  service that was down reads as a service that was down.
- **Why ClawBio:** an LLM asked the same question answers from memory. This skill
  answers from four live responses and tells you when it could not.

This skill is for research triage only. It does not infer causality, rank
therapeutic value, or make clinical recommendations.

## Core Capabilities

1. Accept a gene or protein symbol and an optional disease term.
2. Retrieve the reviewed human canonical entry from UniProt.
3. Resolve the gene and the disease to their Open Targets platform identifiers
   and read back their canonical names. **This is identifier resolution, not an
   association score** — see Gotchas.
4. Retrieve recent PubMed hits, newest first.
5. Retrieve ClinicalTrials.gov records matching the target and disease terms.
6. Produce `evidence.json`, `result.json` and a Markdown report, each carrying a
   per-source status.

## Scope

**One skill, one task.** It gathers and normalises public evidence for one
target. It does not weight, score, rank or combine the sources, and it makes no
judgement about the target.

## Input Formats

| Argument | Required | Example | Notes |
|---|---|---|---|
| `--gene` | Yes, unless `--demo`, `--input` or `--cached` | `IL6R` | One HGNC symbol: letters, digits, hyphens, dots, underscores. A value with a space, colon or wildcard is refused, because the symbol goes into a UniProt query string |
| `--disease` | No | `coronary artery disease` | Free text. Without it the Open Targets step is `skipped`, not failed |
| `--input` | No | `query.json` | JSON object with `gene`, and optionally `disease`, `max_papers`, `max_trials` |
| `--cached` | No | `saved.json` | Replay a saved evidence bundle; makes no network call |
| `--output` | Yes | `~/otem-out` | Output directory |
| `--max-papers` | No | `5` | 1 to 20 inclusive; default 5 |
| `--max-trials` | No | `5` | 1 to 20 inclusive; default 5 |
| `--demo` | No | `--demo` | Replays the bundled synthetic bundle; **no network** |

## Workflow

1. **Validate**: gene symbol shape, and the 1-20 bounds on `--max-papers` and
   `--max-trials`. A bad argument exits 2 with a message, writing nothing.
2. **Resolve the query** from `--gene`, `--input`, `--cached` or `--demo`.
3. **Query the four services**, each independently. A failure in one does not
   abort the others; it records `status: unavailable` for that source only.
4. **Normalise** into one evidence object with a per-source status.
5. **Write** `report.md`, `evidence.json`, `metadata.json`, `result.json` and the
   RO-Crate record.
6. **Write the reproducibility bundle**:
   - `reproducibility/commands.sh` — the command that re-runs this query (portable `$CLAWBIO_ROOT` / `$OUTPUT_DIR` paths)
   - `reproducibility/environment.yml` — pinned Conda/pip environment
   - `ro-crate-metadata.json` — RO-Crate 1.1 provenance record (run params, outputs, script)
   - `reproducibility/checksums.sha256` — written last; SHA-256 of every output above, relative to the output dir
7. **Report** (agent): give the per-source status before the findings, and never
   present an `unavailable` section as an absence of evidence.

## Output Structure

```
<output_dir>/
├── report.md
├── evidence.json
├── metadata.json
├── result.json
├── ro-crate-metadata.json
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

Verify with `cd <output_dir> && sha256sum -c reproducibility/checksums.sha256`.

## CLI Reference

Commands run from the **ClawBio folder** — two levels above this skill folder.
When the skill is installed as a plugin the agent's working directory is not the
ClawBio checkout, so `cd` there first, and point `--output` at a directory in the
**user's** folder, never inside the skill.

```bash
# Demo: synthetic cached bundle, no network
python skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py \
  --demo --output ~/otem-demo

# A real target
python skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py \
  --gene IL6R --disease "coronary artery disease" --output ~/otem-il6r

# From a query file
python skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py \
  --input skills/omics-target-evidence-mapper/examples/demo_input.json --output ~/otem-il6r

# Replay a saved bundle, offline
python skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py \
  --cached ~/otem-il6r/evidence.json --output ~/otem-replay
```

Exit code 2 with an `error:` line means a bad argument, an unreadable input, or a
gene symbol that is not usable. Nothing is written in that case. A run where
every source was unreachable still exits 0 and writes a report — the report and
`result.json` say so (`"ok": false`, `"status": "degraded"`).

## Demo

`--demo` replays `reference/demo_evidence.json`, a synthetic bundle. It makes no
network call, so it works offline and is byte-stable between runs apart from the
timestamps. Every identifier in it is a placeholder chosen so it cannot be
mistaken for a real record: `DEMOGENE1` is not an HGNC symbol, `X00000` is not an
issued UniProt accession, the PMIDs are zero-padded eight-digit placeholders, and
`NCT00000000` is the reserved all-zero registry number. The report opens with a
SYNTHETIC DEMO RUN banner.

## Algorithm / Methodology

The skill issues four independent lookups and normalises their replies. Each
block ends with one of five statuses, and the distinction between them is the
point of the skill:

| Status | Meaning |
|---|---|
| `ok` | The source answered and returned something |
| `no_result` | The source answered and returned nothing |
| `unavailable` | The source could not be reached, or returned an error |
| `skipped` | Not queried — the Open Targets step needs a disease term |
| `partial` | Open Targets resolved only one of the gene and the disease |

1. **UniProt**: `GET rest.uniprot.org/uniprotkb/search` with
   `gene_exact:<symbol> AND reviewed:true AND organism_id:9606`, size 1 — the
   reviewed human entry only. Reads `primaryAccession`, `uniProtkbId`,
   `proteinDescription.recommendedName.fullName.value` and `organism`.
2. **Open Targets**: two GraphQL calls to
   `api.platform.opentargets.org/api/v4/graphql` — a `search` to resolve the gene
   to an Ensembl gene ID and the disease term to an EFO ID, then a lookup of each
   one's canonical name and biotype/description.
3. **PubMed**: E-utilities ESearch (`sort=pub date`, `retmax=--max-papers`) then
   ESummary over the returned PMIDs. The request carries `tool=clawbio` as NCBI's
   usage policy asks; no email or user detail is sent.
4. **ClinicalTrials.gov**: `GET /api/v2/studies` with `query.term` and
   `pageSize=--max-trials`. Reads `nctId`, `briefTitle`, `overallStatus` and the
   **first** phase in `designModule.phases`.

## Example Queries

- "What public evidence is there for IL6R in coronary artery disease?"
- "Give me a first-pass triage on TYK2."
- "Pull the trials and recent papers for this target."

## Example Output

`report.md` from `--demo`, abridged:

```markdown
# Omics-to-Target Evidence Mapper Report

> **SYNTHETIC DEMO RUN.** Every identifier below is a placeholder from a cached
> demo bundle. [...]

## Source status

| Source | Status |
|---|---|
| UniProt | ok |
| Open Targets | ok |
| PubMed | ok |
| ClinicalTrials.gov | ok |

## Target Summary
- Status: ok
- UniProt accession: X00000
- UniProt ID: DEMO1_HUMAN
- Protein name: Synthetic demo receptor 1
- Organism: Homo sapiens

## Disease Association
- Status: ok
- Matched target: DEMOGENE1 (ENSG00000000000)
- Matched disease: synthetic inflammatory disease (EFO_0000000)
- This step resolves identifiers and canonical names; it does not retrieve an association score.

## Literature Snapshot
- PMID: 00000001
  - Title: Synthetic demo record 1: placeholder title, not a real publication
```

With every source down, the report instead opens with:

```markdown
> **4 of 4 sources were unavailable: UniProt, Open Targets, PubMed,
> ClinicalTrials.gov.** That evidence was not assessed. An unreachable service is
> not the same as a search that found nothing, so do not read any section below
> as an absence of evidence for this target.
```

## How to Interpret the Result

- **Read the source status table before anything else.** `unavailable` and
  `no_result` look identical in the body of the report and mean opposite things.
- **A matched Open Targets identifier is not an association.** It means the gene
  symbol and the disease term both resolved to platform IDs. It says nothing
  about whether the platform links them, and nothing about how strongly.
- **The literature snapshot is the most recent N hits, not the best N.** It is
  sorted by publication date and capped at `--max-papers`; it is a sample of the
  field, not a review.
- **Trial counts are capped the same way.** `--max-trials 5` returning 5 records
  means "at least 5", not "5".
- **`status: partial`** means one half of the Open Targets lookup failed. Check
  `target_resolved` and `disease_resolved` in `evidence.json`: an unresolved gene
  symbol is usually an alias or a typo.
- **One `ok` source is not corroboration.** Four sources agreeing is still four
  views of the same literature.

## Dependencies

**Required**: `requests` >= 2.31. Nothing else; `--demo` and `--cached` need no
network at all.

## Gotchas

- **The model will want to call the Open Targets block an association score.** Do not.
  The skill resolves identifiers and reads canonical names. There is no score, no
  evidence count and no datatype breakdown in the output, and reporting "Open Targets
  confirms the association" from a matched EFO ID is an invented finding. Why: the
  block is named `disease_association`, which invites the reading.
- **The model will want to read an unreachable source as a negative result.** Do not.
  `status: unavailable` means nobody looked. "No trials found" and "the registry was
  unreachable" lead to opposite decisions about a target, and the report deliberately
  prints different sentences for them.
- **The model will want to answer the question from memory anyway, under a caveat.** Do
  not. "None of this was verified today, but from background knowledge..." followed by
  drug names, trial names and approval dates is the single worst failure of this skill:
  it is the answer the user asked for, in the voice of a lookup that did not happen, and
  a caveat two lines up does not travel into the slide they paste it onto. When every
  source is `unavailable`, the complete answer is: nothing was retrieved, here is why,
  here is the command to run where the databases are reachable. If the user then asks
  what you know unaided, answer that as a separate question they have chosen to ask.
- **The model will want to quote the demo's PMIDs and NCT number.** Do not. They are
  placeholders (`00000001`, `NCT00000000`) and the report says so in its first line. Run
  with `--gene` before citing anything.
- **The model will want to treat the literature snapshot as a review.** Do not. It is
  the N most recent hits for a free-text search, sorted by date. A target with three
  landmark papers from 2015 and nothing since will show three 2026 reviews instead.
- **The model will want to pass an alias or a protein name as `--gene`.** Do not. The
  UniProt query is `gene_exact`, so `IL-6R` or `interleukin 6 receptor` returns nothing
  and the report says `no_result` for a target that exists. Use the HGNC symbol.
- **The model will want to compare two targets by their hit counts.** Do not. The counts
  are capped by `--max-papers` and `--max-trials` and reflect search-term specificity: a
  gene symbol that is also an English word inflates both.

## Safety

- **Local-first**: the only data leaving the machine is the gene symbol and the
  disease term the user typed, sent to four public services. No patient data is
  involved, and `--demo` and `--cached` send nothing at all.
- **Disclaimer**: every `report.md` ends with the ClawBio medical disclaimer —
  *"ClawBio is a research and educational tool. It is not a medical device and
  does not provide clinical diagnoses. Consult a healthcare professional before
  making any medical decisions."*
- **Audit trail**: command, environment, RO-Crate record and checksums on every run.
- **No hallucinated science**: every value in the report comes from a response or
  is marked as a cached demo placeholder. Nothing is inferred.
- **No causal claim**: an association in Open Targets, a paper in PubMed and a
  trial in the registry are each a statement that someone looked, not that
  something is true.

### When to Refuse or Warn

- **Warn** whenever `result.json` has `"ok": false` — at least one source was
  unreachable — and name which, before giving any finding.
- **Refuse** to say a target "has no evidence" from a run where any source was
  unavailable.
- **Refuse** to turn this output into a GO/NO-GO judgement; hand the evidence to
  `target-validation-scorer`, which has a published rubric.
- **Refuse** to answer a patient's treatment question from a trial list. A trial
  record is not an eligibility assessment.
- **Warn** when the run is `--demo` or `--cached`: no live lookup happened.

## Agent Boundary

The agent (LLM) dispatches and explains. The skill (Python) executes. The agent
must NOT fill in a source the skill reported as `unavailable` from its own
memory — not even labelled as unverified background — invent a PMID, accession or NCT ID, turn identifier resolution into an
association claim, or present the synthetic demo as a real result.

## Integration with Bio Orchestrator

**Trigger conditions**: the orchestrator routes here on target-evidence and
target-triage phrasing with a gene symbol, and when the user asks what is known
about a gene without naming a score or a ranking.

**Chaining partners**:
- `target-validation-scorer`: this skill's `evidence.json` is a starting point
  for its `evidence` block — but the dimensions it scores need numbers this skill
  does not retrieve, so fill those in before scoring.
- `pubmed-summariser`: takes the PMIDs here and reads them properly.
- `clinical-trial-finder`: takes the trial question further than a term match.
- `gwas-lookup`: supplies the human genetic evidence this skill does not cover.

## Maintenance

- **Review cadence**: quarterly, or when any of the four APIs changes a version.
- **Staleness signals**: the UniProtKB REST response shape; an Open Targets
  GraphQL schema release; the E-utilities usage policy; a ClinicalTrials.gov v2
  field rename. All four parsers read nested keys and would return `no_result`,
  not an error, if a key moved — a run that reports `no_result` for a
  well-studied target is the signal to check.
- **Deprecation**: retire if Open Targets ships one endpoint that returns all
  four views with provenance.

## Citations

- [UniProtKB](https://www.uniprot.org/); reviewed human protein entries
- [Open Targets Platform](https://platform.opentargets.org/); target and disease identifier resolution
- [NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25497/); PubMed search and summary, and the usage policy this skill follows
- [ClinicalTrials.gov API v2](https://clinicaltrials.gov/data-api/api); trial records
