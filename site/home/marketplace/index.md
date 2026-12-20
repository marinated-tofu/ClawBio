---
title: 'BioSkill Marketplace — OpenClaw Biology Skills'
description: 'Curated biology and biomedical AI agent skills from across GitHub, with their OpenClaw readiness.'
page: marketplace
repos:
  - org: ClawBio
    name: ClawBio
    url: 'https://github.com/ClawBio/ClawBio'
    description: >-
      Bioinformatics-native AI agent skill library. Local-first genomic analysis with reproducibility bundles; the live
      catalogue is skills/catalog.json.
    keywords: clawbio genomics pharmacogenomics single-cell gwas prs equity nutrigenomics ancestry variant galaxy
    skills: 28
    stars: 342
    starsText: '342'
    forks: 50
    forksText: '50'
    readiness: ready
    tags:
      - PGx
      - GWAS
      - scRNA
      - equity
      - Galaxy
    checklist:
      - ['y', SKILL.md + YAML frontmatter]
      - ['y', metadata.openclaw section]
      - ['y', trigger_keywords routing]
      - ['y', Python CLI + api.py]
      - ['y', 'pytest suites (2,318 tests)']
      - ['y', Demo data & --demo flag]
      - ['y', result.json output]
      - ['y', Reproducibility bundle]
  - org: GPTomics
    name: bioSkills
    url: 'https://github.com/GPTomics/bioSkills'
    description: >-
      425 bioinformatics SKILL.md files across 62 categories. RNA-seq, variant analysis, sequencing QC, pathways,
      single-cell, and epigenomics.
    keywords: gptomics bioskills rnaseq single-cell variant sequencing epigenomics pathways differential expression
    skills: 425
    stars: 331
    starsText: '331'
    forks: 52
    forksText: '52'
    readiness: ready
    tags:
      - RNA-seq
      - scRNA
      - variants
      - epigenomics
    checklist:
      - ['y', SKILL.md with methodology]
      - ['y', Structured for AI agents]
      - ['y', Code patterns & best practices]
      - [p, OpenClaw frontmatter (varies)]
      - ['n', No Python CLI scripts]
      - ['n', No test suites]
  - org: FreedomIntelligence
    name: OpenClaw-Medical-Skills
    url: 'https://github.com/FreedomIntelligence/OpenClaw-Medical-Skills'
    description: >-
      Largest open-source medical AI skills library. 869 skills covering clinical research, genomics, drug discovery,
      biomedical ontologies, and lab automation.
    keywords: freedomintelligence medical clinical genomics drug discovery ontology hpo snomed alphafold crispr
    skills: 869
    stars: 1037
    starsText: '1,037'
    forks: 123
    forksText: '123'
    readiness: ready
    tags:
      - clinical
      - drug discovery
      - AlphaFold
      - CRISPR
    checklist:
      - ['y', SKILL.md format]
      - ['y', OpenClaw-compatible]
      - ['y', Categorized skill directory]
      - [p, Quality varies (869 entries)]
      - ['n', Methodology-only (no scripts)]
  - org: wu-yc
    name: LabClaw
    url: 'https://github.com/wu-yc/LabClaw'
    description: >-
      Skill operating layer for Stanford LabOS. 211 production-ready SKILL.md files for biomedical AI — biology, lab
      automation, drug discovery, and data science.
    keywords: labclaw stanford labos drug discovery metabolic modeling phylogenetics cobra bioservices gget cellxgene
    skills: 211
    stars: 317
    starsText: '317'
    forks: 54
    forksText: '54'
    readiness: ready
    tags:
      - lab automation
      - COBRA
      - gget
      - CELLxGENE
    checklist:
      - ['y', SKILL.md structured format]
      - ['y', OpenClaw-compatible metadata]
      - ['y', Modular skill directory]
      - ['y', When/how/output guidance]
      - ['n', No CLI scripts (methodology-only)]
  - org: K-Dense-AI
    name: claude-scientific-skills
    url: 'https://github.com/K-Dense-AI/claude-scientific-skills'
    description: >-
      250+ scientific database skills with access to UniProt, ChEMBL, Ensembl, AlphaFold DB, and 60+ Python packages
      including BioPython, Scanpy, and RDKit.
    keywords: >-
      kdense scientific uniprot chembl ensembl biopython alphafold pubmed bioinformatics proteomics cheminformatics
      rdkit scanpy
    skills: 250
    stars: 14531
    starsText: 14.5k
    forks: 1585
    forksText: '1,585'
    readiness: partial
    tags:
      - UniProt
      - ChEMBL
      - Ensembl
      - BioPython
    checklist:
      - ['y', SKILL.md files present]
      - [p, Custom format (not full OpenClaw)]
      - ['y', Database API patterns]
      - ['y', MCP server integration]
      - ['n', Missing openclaw.metadata block]
      - ['n', No trigger_keywords]
  - org: the-omics-os
    name: lobster-local
    url: 'https://github.com/the-omics-os/lobster-local'
    description: >-
      Self-evolving agentic framework for bioinformatics. Modular platform with pluggable execution. Download → QC →
      Cluster → Annotate in one conversation.
    keywords: lobster omics multi-omics rnaseq proteomics genomics literature mining scanpy mudata
    skills: 10
    stars: 50
    starsText: '50'
    forks: 4
    forksText: '4'
    readiness: partial
    tags:
      - scRNA-seq
      - proteomics
      - MuData
      - literature
    checklist:
      - ['y', Claude Code integration]
      - ['y', Modular agent routing]
      - [p, Custom skill format]
      - ['n', Not standard SKILL.md]
      - ['n', No OpenClaw metadata]
  - org: Runchuan-BU
    name: BioClaw
    url: 'https://github.com/Runchuan-BU/BioClaw'
    description: >-
      AI-powered bioinformatics assistant from Stanford/Princeton. NanoClaw architecture with BLAST, BWA, PyMOL, FastQC.
      Accessible via WhatsApp.
    keywords: bioclaw stanford princeton blast bwa pymol fastqc whatsapp nanoclaw sequence alignment
    skills: 8
    stars: 178
    starsText: '178'
    forks: 21
    forksText: '21'
    readiness: partial
    tags:
      - BLAST
      - BWA
      - PyMOL
      - FastQC
    checklist:
      - ['y', Built on OpenClaw ecosystem]
      - [p, Container-based skills]
      - ['n', Not standard SKILL.md format]
      - ['n', No OpenClaw metadata block]
      - ['n', WhatsApp-only interface]
  - org: snap-stanford
    name: Biomni
    url: 'https://github.com/snap-stanford/Biomni'
    description: >-
      General-purpose biomedical AI agent from Stanford SNAP. 105 software tools + 150 specialized bio tools + 59
      databases. CRISPR, GWAS, rare disease diagnosis.
    keywords: biomni stanford gwas crispr admet rare disease microbiome drug repurposing clinical snap
    skills: 314
    stars: 2826
    starsText: '2,826'
    forks: 508
    forksText: '508'
    readiness: not-ready
    tags:
      - CRISPR
      - GWAS
      - ADMET
      - rare disease
    checklist:
      - ['y', Comprehensive tool library]
      - ['y', Research-grade evaluation]
      - ['n', Custom Python framework]
      - ['n', No SKILL.md files]
      - ['n', No OpenClaw integration]
      - ['n', Needs full adaptation]
  - org: pritampanda15
    name: bioclaw
    url: 'https://github.com/pritampanda15/bioclaw'
    description: >-
      Bioinformatics agent for NGS analysis and drug design. Pipeline-oriented approach for next-generation sequencing
      workflows.
    keywords: bioclaw ngs drug design nextflow pipeline agent sequencing
    skills: 5
    stars: 0
    starsText: —
    forks: 0
    forksText: —
    readiness: not-ready
    tags:
      - NGS
      - drug design
      - pipelines
    checklist:
      - [p, Bioinformatics domain]
      - ['n', No SKILL.md format]
      - ['n', No OpenClaw metadata]
      - ['n', Custom architecture]
nativeSkills:
  - emoji: "\U0001F48A"
    name: pharmgx-reporter
    description: 'Pharmacogenomics report — 12 genes, 31 SNPs, 51 drugs'
    status: MVP
    live: true
    python: true
    tests: 24
    demo: true
  - emoji: "\U0001F345"
    name: nutrigx-advisor
    description: Nutrigenomics advisor — diet & nutrition genetics
    status: MVP
    live: true
    python: true
    tests: 9
    demo: true
  - emoji: ⚖
    name: equity-scorer
    description: HEIM genomic equity score — population representation
    status: MVP
    live: true
    python: true
    tests: 24
    demo: true
  - emoji: "\U0001F9EC"
    name: genome-compare
    description: IBS genome comparison — vs George Church & ancestry
    status: MVP
    live: true
    python: true
    tests: 28
    demo: true
  - emoji: "\U0001F3B2"
    name: gwas-prs
    description: Polygenic risk scores — PGS Catalog integration
    status: MVP
    live: true
    python: true
    tests: 25
    demo: true
  - emoji: "\U0001F50D"
    name: gwas-lookup
    description: Federated variant query — 9 genomic databases
    status: MVP
    live: true
    python: true
    tests: 15
    demo: true
  - emoji: "\U0001F4CA"
    name: clinpgx
    description: ClinPGx API — gene-drug pharmacogenomic lookup
    status: MVP
    live: true
    python: true
    tests: 32
    demo: true
  - emoji: "\U0001F52C"
    name: scrna-orchestrator
    description: Single-cell RNA-seq pipeline — Scanpy + doublet removal
    status: MVP
    live: true
    python: true
    tests: null
    demo: true
  - emoji: "\U0001F30D"
    name: galaxy-bridge
    description: 'Galaxy tool hub — search & run 8,000+ bioinformatics tools'
    status: MVP
    live: true
    python: true
    tests: null
    demo: true
  - emoji: "\U0001F4C4"
    name: profile-report
    description: Unified personal genomic profile report
    status: MVP
    live: true
    python: true
    tests: null
    demo: true
  - emoji: "\U0001F1EC\U0001F1E7"
    name: ukb-navigator
    description: UK Biobank schema search — semantic field discovery
    status: MVP
    live: true
    python: true
    tests: null
    demo: true
  - emoji: "\U0001F4F8"
    name: data-extractor
    description: Scientific figure digitization — extract data from plots
    status: MVP
    live: true
    python: true
    tests: null
    demo: false
  - emoji: "\U0001F4AC"
    name: bio-orchestrator
    description: Auto-router — routes queries to the right skill
    status: MVP
    live: true
    python: true
    tests: null
    demo: true
  - emoji: "\U0001F3ED"
    name: claw-ancestry-pca
    description: PCA ancestry estimation — population structure
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4C8"
    name: claw-semantic-sim
    description: Semantic similarity — disease neglect & research gaps
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4D6"
    name: lit-synthesizer
    description: 'Literature search — PubMed, bioRxiv, citation graphs'
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F9F0"
    name: vcf-annotator
    description: VEP / ClinVar / gnomAD variant annotation
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F9EE"
    name: struct-predictor
    description: AlphaFold / Boltz protein structure prediction
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F504"
    name: repro-enforcer
    description: 'Reproducibility — Nextflow, Singularity, Conda export'
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4C4"
    name: seq-wrangler
    description: 'Sequence QC — FASTQ, BAM, alignment, trimming'
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F9EA"
    name: claw-metagenomics
    description: Metagenomics profiling & community analysis
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4F7"
    name: drug-photo
    description: Drug photo identification & pill matching
    status: SKILL.md
    live: false
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4DD"
    name: labstep
    description: 'Labstep ELN API — experiments, protocols, inventory'
    status: SKILL.md
    live: true
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4A1"
    name: labstep-sentiment
    description: Research findings & experiment sentiment analysis
    status: SKILL.md
    live: true
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F9EA"
    name: nucleic-acid-analysis
    description: 'Qubit, TapeStation, qPCR data extraction'
    status: SKILL.md
    live: true
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4C1"
    name: read-from-sharepoint
    description: Read lab data from OneDrive/SharePoint (read-only)
    status: SKILL.md
    live: true
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F4CB"
    name: experiment-summary
    description: Generate experiment summary .docx from lab data
    status: SKILL.md
    live: true
    python: false
    tests: null
    demo: false
  - emoji: "\U0001F6E0"
    name: lab-orchestrator
    description: Lab workflow orchestration — routes to sub-skills
    status: SKILL.md
    live: true
    python: false
    tests: null
    demo: false
---

<script setup lang="ts">
import MarketplaceBrowser from '../../.vitepress/theme/home/components/MarketplaceBrowser.vue'
</script>

<header>

<div class="header-badge fade-in"><span class="pulse"></span> OpenClaw Ecosystem</div>

<h1 class="fade-in delay-1">Biology <span class="highlight">Skill</span> Marketplace</h1>

Curated biology & biomedical AI agent skills from across GitHub. Click any column header to sort. Click a row to expand the readiness checklist. {.subtitle .fade-in .delay-2}

</header>

<main>

<MarketplaceBrowser :repos="$frontmatter.repos" :skills="$frontmatter.nativeSkills" total-skills="2,000+">
<template #legend>
<div class="legend-item"> <span class="readiness ready u-p-2px-8px-fs-10px">&#10003; READY</span> SKILL.md + OpenClaw frontmatter </div>
<div class="legend-item"> <span class="readiness partial u-p-2px-8px-fs-10px">~ PARTIAL</span> SKILL.md but missing metadata </div>
<div class="legend-item"> <span class="readiness not-ready u-p-2px-8px-fs-10px">&mdash; FRAMEWORK</span> Needs adaptation </div>
</template>
<template #repos>Repositories</template>
<template #skills>ClawBio Native Skills</template>
</MarketplaceBrowser>

</main>

<footer>

<strong class="u-c-text-secondary">BioSkill Marketplace</strong> — curated by [ClawBio](https://github.com/ClawBio/ClawBio) {.u-mb-8px}

Data sourced from GitHub · March 2026 · [ClawHub Registry](https://github.com/openclaw/clawhub) · [clawbio.github.io](https://clawbio.github.io/)

To submit a skill, follow the OpenClaw SKILL.md template and open a PR. {.u-mt-12px-fs-11px-plus1}

</footer>
