---
url: https://clawbio.ai/ClawBio/next/docs/guide/concepts/architecture.md
description: >-
  ClawBio is a collection of modular AI agent skills for bioinformatics,
  designed around three principles: local-first execution, reproducible
  analysis, and…
---

# ClawBio Architecture

## Overview

ClawBio is a collection of modular AI agent skills for bioinformatics, designed around three principles: local-first execution, reproducible analysis, and composable workflows.

## System Design

ClawBio is easiest to read as a set of layers rather than one monolithic
agent. Each layer has a narrow responsibility:

| Layer                      | Main Files / Components                                                                | Responsibility                                                                                                                           |
| -------------------------- | -------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Interfaces                 | CLI, Python API, OpenClaw gateway, Claude Code                                         | Accept a user request, collect files, and either name a skill directly or ask for routing.                                               |
| Skill self-description     | `skills/<name>/SKILL.md`, optional `skills/<name>/INTENTS.json`, `skills/catalog.json` | Describe what the skill does, what inputs it accepts, how it is invoked, and when it should be considered.                               |
| Routing and planning       | `skills/bio-orchestrator/`, `clawbio/skill_intents.py`, `docs/skill-intents.md`        | Detect file types, headers, keywords, and structured intent descriptors; select a suitable skill or plan a small chain.                  |
| Runner and safety gate     | `clawbio.py` / `clawbio.run_skill()`                                                   | Validate the selected skill, enforce allowed flags, prepare output directories, and launch the skill script.                             |
| Specialist skill execution | `skills/<name>/<script>.py` plus skill-local helpers                                   | Run the domain method and produce skill-owned outputs.                                                                                   |
| Output contract            | `report.md`, `result.json`, `tables/`, `figures/`, `reproducibility/`                  | Return human-readable reports, machine-readable results, preferred artifacts, suggested follow-ups, and replay metadata where supported. |

### Request path

```mermaid
flowchart TD
  accTitle: How a ClawBio request runs
  accDescr: A request arrives from the clawbio CLI, the Python API or an agent host. The Bio Orchestrator or the caller picks a skill. clawbio/cli.py run_skill validates the skill and its flags, records an audit span and runs the skill script as a subprocess, optionally inside the srt sandbox. The script writes report.md, result.json, tables, figures and reproducibility files to the output folder, and the runner returns a structured result, sealed from the model when --sealed is set.

  subgraph IN["Interfaces"]
    direction LR
    CLI["clawbio CLI<br/>python clawbio.py"]
    API["Python API<br/>clawbio.run_skill()"]
    AG["Agent hosts<br/>Claude Code, OpenClaw,<br/>Hermes, Telegram"]
  end
  ORC["skills/bio-orchestrator<br/>file type, header, keywords"]
  INT["clawbio/skill_intents.py<br/>INTENTS.json descriptors"]
  subgraph RUN["Runner: clawbio/cli.py run_skill()"]
    REG["SKILLS registry<br/>+ folder skills"]
    GATE["flag allow-list,<br/>output folder"]
    AUD["audit span<br/>clawbio/common/audit.py"]
    SBX["optional srt sandbox<br/>--sandbox, no network"]
  end
  subgraph SK["skills/#lt;name#gt;/"]
    direction LR
    MD["SKILL.md<br/>contract"]
    PY["script.py<br/>+ clawbio/common helpers"]
  end
  subgraph OUT["Output folder"]
    direction LR
    REP["report.md,<br/>figures/, tables/"]
    RES["result.json"]
    RPR["reproducibility/<br/>commands.sh, checksums"]
  end
  SEAL["clawbio/privacy.py<br/>--sealed result"]
  RET["Back to the caller<br/>summary, next steps"]

  AG -->|"free text or file"| ORC
  INT -.->|"intent descriptors"| ORC
  ORC -->|"chosen skill"| REG
  CLI --> REG
  API --> REG
  REG --> GATE --> AUD --> SBX -->|"subprocess"| PY
  MD -.->|"describes"| PY
  PY --> REP
  PY --> RES
  PY --> RPR
  RES --> SEAL --> RET
```

Every arrow is code in this repository: `clawbio run <skill>` and `clawbio.run_skill()` both end in
`clawbio/cli.py` `run_skill()`, which resolves the name against the `SKILLS` registry (plus folder
skills that only have a `SKILL.md`), refuses flags a skill has not allow-listed, records the run in
the audit log and starts the script with the current Python. Agent hosts reach the same function; the
Hermes `clawbio-privacy` plugin (`integrations/hermes/`) adds `--sealed` so genomic results go to the
user, not the model.

## Routing Logic

The Bio Orchestrator routes requests based on:

1. **File extension**: `.vcf` -> equity-scorer/vcf-annotator, `.fastq` -> seq-wrangler, etc.
2. **Keyword matching**: "diversity" -> equity-scorer, "structure" -> struct-predictor, etc.
3. **User intent**: Explicit skill names override automatic routing.
4. **Chaining**: Multi-step requests trigger sequential skill invocation with output piping.

## Skill Independence

Every skill works standalone. The Bio Orchestrator adds:

* Automatic routing (user does not need to know skill names)
* Multi-skill chaining (pipe output of one skill to the next)
* Unified reporting (combine results from multiple skills)
* Access to skill-defined reproducibility outputs where a routed skill implements them

A user can invoke any skill directly without the orchestrator.

## Skill Self-Description

Skills describe themselves before they execute. `SKILL.md` is the primary
human- and agent-readable contract: it records the domain method, expected
inputs, outputs, safety boundaries, demo commands, and gotchas. Python scripts
are implementations of that contract, not replacements for it.

Some skills also publish optional intent descriptors in `INTENTS.json` or
`skill_intents.json`; see [docs/skill-intents.md](/guide/concepts/skill-intents) for the
descriptor schema. These files are data-only routing metadata for chat adapters
and planners: aliases, trigger terms, slot extraction rules, safe execution
plans, and confirmation gates. They do not grant new shell powers or new CLI
flags; `clawbio.py` still enforces the registered allow-list.

Together, `SKILL.md`, optional intent descriptors, and `skills/catalog.json`
let agents discover what a skill can do without scraping prose from previous
chat sessions.

## Data Flow

```mermaid
flowchart TD
  accTitle: Data flow inside one skill run
  accDescr: Input files are validated, processed, turned into results and figures, written as result.json and preferred artifacts, assembled into a Markdown report and, for skills that use the shared helpers, exported with replay commands, an environment file and checksums.

  A["Input File(s)"] --> B["Validation (file type, format, size checks)"]
  B --> C["Processing (skill-specific computation)"]
  C --> D["Results (tables, metrics, intermediate files)"]
  D --> E["Visualisation (matplotlib/seaborn figures)"]
  E --> F["Structured Output (result.json + preferred artifacts)"]
  F --> G["Report Assembly (markdown + embedded figures)"]
  G -.->|"where supported"| H["Optional Reproducibility Export (helper-backed commands, environment, checksums)"]
```

The same run may also expose UI-facing fields from `result.json`, including
`chat_summary_lines`, `preferred_artifacts`, `workflow_state`,
`suggested_actions`, and `contract_alerts`. These fields let chat or GUI
frontends render compact summaries, offer deterministic next steps, and surface
contract/path mismatches without inventing follow-up commands. See
[docs/skill-action-contract.md](/guide/concepts/skill-action-contract) for the canonical
schema reference.

## Structured Next Steps

Where supported, a skill can describe valid follow-up actions in its
`result.json` output:

* `workflow_state`: the lifecycle, label, and stable state identity for the
  completed run.
* `preferred_artifacts`: files the UI should surface first.
* `suggested_actions`: deterministic next-step requests, such as "show top
  results" or "summarise by category".
* `chat_summary_lines`: short skill-authored text suitable for chat adapters.

This keeps next-step menus tied to the skill's own state rather than to an
agent's guess. Not every skill emits these fields yet; skills without them still
return the standard report and output bundle.

## Privacy Model

ClawBio is local-first, which means something specific rather than absolute:

* **The `clawbio` package makes no network calls.** No telemetry, no update checks, no analytics. The audit layer (`clawbio/common/audit.py`) writes to a local JSONL file only.
* **Most skills never touch the network.** They read your files, compute, and write to the output directory.
* **Some skills do reach external services**, and they fall into classes: reference data downloads (nothing of yours is sent), query terms you typed (gene symbols, rsIDs, free text), your variants (VEP, gnomAD and ClinVar lookups send chromosome, position and alleles from your VCF), and whole sequences or files uploaded to a hosted model or platform (the `gi-*` skills, `galaxy-bridge --run`). Each such skill is listed by name, with what it sends, in [data-handling.md](/guide/concepts/data-handling), and `tests/test_data_handling_doc.py` fails if a networked skill is missing from that page.
* **Nothing is sent unless you run the skill.** `--demo` runs are offline except where the page says otherwise. Credentials are read from environment variables and never stored by ClawBio.
* **File access scoping**: skills operate within the current working directory by default. Access to parent directories requires user confirmation.

ClawBio does not currently offer a local backend for the Ensembl VEP-dependent skills, so a fully air-gapped deployment must exclude them or supply its own annotation source.

## Reproducibility Contract

ClawBio's validated reproducibility contract is not universal across every skill. For skills that use the shared reproducibility helpers, the output directory typically includes:

1. **`reproducibility/commands.sh`**: A replay command for the skill run without needing the original agent session.
2. **`reproducibility/environment.yml`**: A suggested Conda environment snapshot for the run.
3. **`reproducibility/checksums.sha256`**: SHA-256 hashes for selected output files.
4. **Optional extras**: Some skills may emit additional provenance files such as `runtime-lock.json` or other lock metadata.

Important boundaries:

* Reproducibility behavior can vary by skill.
* Replays may still require external tools or the original input files to be present locally.
* `analysis_log.md` is not a guaranteed output for every skill.
* Portable replay scripts reduce path friction, but they are not a blanket promise that every run will reproduce unchanged on every machine.

See `docs/reproducibility.md` for the user workflow and a concrete `multiqc-reporter` example.

## Skill Packaging

Each skill is a directory containing:

```text
skill-name/
├── SKILL.md          # Required: YAML frontmatter + markdown instructions
├── skill_name.py     # Optional: Python implementation
├── utils.py          # Optional: shared utilities
├── tests/            # Optional: test cases
│   └── test_skill.py
└── examples/         # Optional: example inputs/outputs
    ├── input.vcf
    └── expected_output.md
```

The SKILL.md is the primary artifact. The Python files are supporting code that the agent invokes via shell commands. This separation means:

* Skills can be reviewed as markdown (human-readable)
* Python code can be tested independently
* Skills work with any compatible agent platform, not just OpenClaw

## Catalogue, docs and deployment

```mermaid
flowchart TD
  accTitle: How the skill catalog and the docs site are built and deployed
  accDescr: scripts/generate_catalog.py reads every SKILL.md and the SKILLS registry in clawbio/cli.py and writes skills/catalog.json. The docs generator site/.vitepress/scripts/generate.mts turns the repository's Markdown and the catalog into VitePress pages, and VitePress builds them. The Docs site workflow builds and checks every pull request. On main, the Deploy site workflow waits for a green Docs site run, builds clawbio.ai's root pages and docs in one VitePress build (live numbers from build-time data loaders) and publishes clawbio.ai with the docs at /docs/ to GitHub Pages. Forks publish a preview to their own gh-pages branch.

  subgraph SRC["Sources"]
    direction LR
    SKMD["skills/*/SKILL.md"]
    REGY["clawbio/cli.py<br/>SKILLS registry"]
    MDS["docs/*.md, README.md,<br/>CONTRIBUTING.md, ..."]
  end
  GEN["scripts/generate_catalog.py"]
  CAT["skills/catalog.json"]
  SGEN["site/.vitepress/scripts/<br/>generate.mts"]
  VP["vitepress build<br/>site/.vitepress/dist"]
  subgraph CI["GitHub Actions"]
    direction LR
    DOCS["docs.yml: build, axe,<br/>Lighthouse, visual, guard"]
    PAGES["pages.yml on main:<br/>root pages + /docs/"]
    PREV["preview.yml on forks:<br/>gh-pages preview"]
  end
  LIVE["clawbio.ai<br/>GitHub Pages"]

  SKMD --> GEN
  REGY --> GEN
  GEN --> CAT
  CAT --> SGEN
  SKMD --> SGEN
  MDS --> SGEN
  SGEN --> VP --> DOCS
  DOCS -->|"green run required"| PAGES --> LIVE
  VP --> PREV
```

`skills/catalog.json` is the machine-readable index agents read; CI fails when it is out of date
with the `SKILL.md` files. The docs site is rebuilt from the same files, so a skill's page, the
catalogue and the CLI registry cannot drift apart. See
[site/README.md](/community/) for the checks each docs job runs.

## Integration with OpenBio

The existing [OpenBio skill](https://github.com/openclaw/skills) provides API access to:

* PDB (protein structures)
* UniProt (protein sequences and annotations)
* ChEMBL (bioactivity data)
* Pathway databases

ClawBio skills can call OpenBio for database lookups while keeping all computation local. For example, Struct Predictor might use OpenBio to fetch a reference structure from PDB, then run local AlphaFold for comparison.

## Extensibility

New skills follow the template at `templates/SKILL-TEMPLATE.md`. The Bio Orchestrator routing table is designed to be extended: add a new entry mapping file types or keywords to your skill, and the orchestrator routes to it automatically.

Community submissions go through ClawHub or direct PR to this repository. 🦖
