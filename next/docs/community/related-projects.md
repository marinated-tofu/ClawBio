---
url: https://clawbio.ai/docs/community/related-projects.md
description: "Biology and biomedical AI agent skill projects across GitHub, beside ClawBio, with their readiness for OpenClaw."
---

OpenClaw Ecosystem

# Related projects

Curated biology & biomedical AI agent skills from across GitHub. ClawBio's own skills are in the [skill catalogue](/docs/skills/).

Readiness for the OpenClaw ecosystem: Ready SKILL.md + OpenClaw frontmatter · Partial SKILL.md but missing metadata · Framework Needs adaptation

## Repositories

| Repository                                                                                                      | Description                                                                                                                                                  | Skills |                                                  Stars |                                                  Forks | OpenClaw ready            | Domain                                      |
| --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -----: | -----------------------------------------------------: | -----------------------------------------------------: | ------------------------- | ------------------------------------------- |
| [bioSkills](https://github.com/GPTomics/bioSkills) · GPTomics                                                   | 425 bioinformatics SKILL.md files across 62 categories. RNA-seq, variant analysis, sequencing QC, pathways, single-cell, and epigenomics.                    |    425 |                          {stars('GPTomics/bioSkills')} |                          {forks('GPTomics/bioSkills')} | Ready       | RNA-seq, scRNA, variants, epigenomics       |
| [OpenClaw-Medical-Skills](https://github.com/FreedomIntelligence/OpenClaw-Medical-Skills) · FreedomIntelligence | Largest open-source medical AI skills library. 869 skills covering clinical research, genomics, drug discovery, biomedical ontologies, and lab automation.   |    869 | {stars('FreedomIntelligence/OpenClaw-Medical-Skills')} | {forks('FreedomIntelligence/OpenClaw-Medical-Skills')} | Ready       | clinical, drug discovery, AlphaFold, CRISPR |
| [LabClaw](https://github.com/wu-yc/LabClaw) · Stanford                                                          | Skill operating layer for Stanford LabOS. 211 production-ready SKILL.md files for biomedical AI — biology, lab automation, drug discovery, and data science. |    211 |                               {stars('wu-yc/LabClaw')} |                               {forks('wu-yc/LabClaw')} | Ready       | lab automation, COBRA, gget, CELLxGENE      |
| [claude-scientific-skills](https://github.com/K-Dense-AI/claude-scientific-skills) · K-Dense AI                 | 250+ scientific database skills with access to UniProt, ChEMBL, Ensembl, AlphaFold DB, and 60+ Python packages including BioPython, Scanpy, and RDKit.       |    250 |         {stars('K-Dense-AI/claude-scientific-skills')} |         {forks('K-Dense-AI/claude-scientific-skills')} | Partial | UniProt, ChEMBL, Ensembl, BioPython         |
| [BioClaw](https://github.com/Runchuan-BU/BioClaw) · Stanford / Princeton                                        | AI-powered bioinformatics assistant from Stanford/Princeton. NanoClaw architecture with BLAST, BWA, PyMOL, FastQC. Accessible via WhatsApp.                  |      8 |                         {stars('Runchuan-BU/BioClaw')} |                         {forks('Runchuan-BU/BioClaw')} | Partial | BLAST, BWA, PyMOL, FastQC                   |
| [Biomni](https://github.com/snap-stanford/Biomni) · Stanford SNAP                                               | General-purpose biomedical AI agent from Stanford SNAP. 105 software tools + 150 specialized bio tools + 59 databases. CRISPR, GWAS, rare disease diagnosis. |    314 |                        {stars('snap-stanford/Biomni')} |                        {forks('snap-stanford/Biomni')} | Framework  | CRISPR, GWAS, ADMET, rare disease           |

## Readiness checklists

Each project's readiness checklist: ✓ has it, ~ in part, — missing.

### bioSkills Ready {#bioskills}

- ✓ SKILL.md with methodology
- ✓ Structured for AI agents
- ✓ Code patterns & best practices
- ~ OpenClaw frontmatter (varies)
- — No Python CLI scripts
- — No test suites

### OpenClaw-Medical-Skills Ready {#openclaw-medical-skills}

- ✓ SKILL.md format
- ✓ OpenClaw-compatible
- ✓ Categorized skill directory
- ~ Quality varies (869 entries)
- — Methodology-only (no scripts)

### LabClaw Ready {#labclaw}

- ✓ SKILL.md structured format
- ✓ OpenClaw-compatible metadata
- ✓ Modular skill directory
- ✓ When/how/output guidance
- — No CLI scripts (methodology-only)

### claude-scientific-skills Partial {#claude-scientific-skills}

- ✓ SKILL.md files present
- ~ Custom format (not full OpenClaw)
- ✓ Database API patterns
- ✓ MCP server integration
- — Missing openclaw.metadata block
- — No trigger_keywords

### BioClaw Partial {#bioclaw}

- ✓ Built on OpenClaw ecosystem
- ~ Container-based skills
- — Not standard SKILL.md format
- — No OpenClaw metadata block
- — WhatsApp-only interface

### Biomni Framework {#biomni}

- ✓ Comprehensive tool library
- ✓ Research-grade evaluation
- — Custom Python framework
- — No SKILL.md files
- — No OpenClaw integration
- — Needs full adaptation

---

Data sourced from GitHub · March 2026 · descriptions, skill counts and checklists. Stars and forks: {countedFrom}. Sources: [ClawHub Registry](https://github.com/openclaw/clawhub).

To submit a skill, follow the OpenClaw SKILL.md template and open a PR.
