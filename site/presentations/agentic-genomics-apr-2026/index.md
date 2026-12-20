---
title: 'Agentic Genomics Workshop | 22 April 2026 | ClawBio'
description: 'Slides: Agentic Genomics Workshop | 22 April 2026 | ClawBio.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/agentic-genomics-apr-2026.css'
</script>

<SlideDeck :total="19" class="cb-deck--agentic-genomics-apr-2026">

<DeckSlide :n="0" class="title-slide center">

<DeckBox class="title-badge">

![ClawBio logo](/docs/assets/clawbio-logo.jpeg)ClawBio Workshop
{.bare}

</DeckBox>

# Agentic _Genomics_

Hands-on with AI for Variant Interpretation and GWAS
{.big}

Dr Manuel Corpas · University of Westminster · 22 April 2026

</DeckSlide>

<DeckSlide :n="1">

## Agentic engineering: the new frontier

Biology has become a data-saturated science. The tools to analyse it have not kept up.
{.big .bright}

A single human genome produces three billion base pairs. Clinical interpretation requires alignment, variant calling, functional annotation, literature cross-referencing, and synthesis into actionable reports. Each step depends on specialised software with its own dependencies, version histories, and configuration requirements.

Workflow managers (Nextflow, Snakemake, Galaxy) emerged because manual orchestration is unsustainable. Yet even with these frameworks, a biologist who wants to analyse their own sequencing data must either learn to code, hire someone who can, or rely on graphical interfaces that may not support the analysis they need.

</DeckSlide>

<DeckSlide :n="2">

## The models are good enough. The harness is not.

Modern LLMs can write, debug, and execute code. They can plan multi-step operations, adapt based on intermediate results, and coordinate dozens of tools.

But a general-purpose LLM generating bioinformatics code from scratch is unreliable. Output varies between sessions. It lacks the specificity that domain experts build into workflows over years. It halluccinates gene-drug associations and invents variant classifications.

<DeckBox class="callout danger">

**The problem is not the model.** The problem is the harness: what constrains the model, what tools it can call, what guardrails prevent silent errors. Agentic engineering is the discipline of building that harness.

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

## What is agentic AI?

The first wave of LLMs in the life sciences was **information retrieval**: summarising papers, answering questions about pathways, extracting structured data from text. Useful but incremental.

The second wave is qualitatively different. When connected to file systems, databases, and command-line tools, LLMs become **autonomous agents** that plan multi-step operations, execute them, and adapt based on intermediate results.

<DeckBox class="callout">

**The shift:** from AI that _tells you things_ to AI that _does things_. The researcher's role shifts from constructing the analysis to evaluating it.

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

## What is an agent?

> Agentic genomics is the use of autonomous AI agents, powered by large language models and operating within domain-constrained skill libraries, to discover, plan, execute, and iteratively refine multi-step genomic analyses, where the agent exercises runtime decision-making over tool selection, parameterisation, error handling, and output evaluation.

Corpas, Fatumo, Guio. "Agentic Genomics: From Pipeline Automation to Autonomous Validation."
{.s1}

Four necessary conditions: **autonomy** (runtime decisions), **domain constraint** (skill libraries, not ad hoc code), **iterative refinement** (error diagnosis and self-repair), and **natural language mediation** (no programming required).
{.s2}

</DeckSlide>

<DeckSlide :n="5">

## How does it work?

<DeckBox class="compare">

<DeckBox class="compare-col old">

### Traditional workflow {.red}

- Researcher writes code
- Configures tools manually
- Runs pipeline
- Interprets results

**Bottleneck: code production**{.red}

</DeckBox>

<DeckBox class="compare-col new">

### Agentic workflow {.green}

- Researcher describes intent in natural language
- Agent discovers and executes skills from a library
- Agent handles errors and adapts
- Researcher validates results

**Bottleneck: validation and judgement**{.green}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

## Why is it useful?

| Metric                     | Human-directed                   | Agent-mediated                   |
| -------------------------- | -------------------------------- | -------------------------------- |
| **Setup time**             | 2-4 hours                        | 5-15 minutes                     |
| **Monitoring required**    | Continuous                       | Minimal (agent handles errors)   |
| **Reproducibility**        | Variable                         | High (skill specification fixed) |
| **Error recovery**         | Manual debugging                 | Automated diagnosis and repair   |
| **Prerequisite expertise** | Bioinformatics training          | Domain knowledge for validation  |
| **Primary failure mode**   | Config errors, version conflicts | Silent plausible-looking errors  |

Comparative analysis across exome and scRNA-seq workflows (Corpas, Fatumo, Guio).
{.s3}

</DeckSlide>

<DeckSlide :n="7" class="section-slide center">

# How does this apply to _genomics_?

</DeckSlide>

<DeckSlide :n="8">

## What is ClawBio?

An open-source toolkit of AI agent skills for genomic analysis.
{.big .bright}

A skill is a self-contained, versioned unit of bioinformatics functionality: a SKILL.md contract that encapsulates code, configuration, data references, I/O specifications, and test suites. The AI reads the contract; it never overrides it.

<DeckBox class="stats s2">

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">40+</DeckBox><DeckBox tag="span" class="label">bioinformatics skills</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">737+</DeckBox><DeckBox tag="span" class="label">GitHub stars</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">754</DeckBox><DeckBox tag="span" class="label">registered today</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">0</DeckBox><DeckBox tag="span" class="label">cost</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

## How can it help me do better research?

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### Variant interpretation

VEP, ClinVar, gnomAD, ACMG classification, pharmacogenomics via CPIC. One command, structured report.

</DeckBox>

<DeckBox class="card">

### GWAS + PRS

Query 9 databases in parallel, compute polygenic risk scores, fine-map loci with SuSiE. All from summary statistics.

</DeckBox>

<DeckBox class="card">

### Equity audits

HEIM equity scorer measures how well a dataset represents diverse populations. Flags ancestry bias in analyses.

</DeckBox>

</DeckBox>

<DeckBox class="callout s2">

**Today you will use two of these.** Session 1: annotate a real genome and discover clinical findings. Session 2: run a GWAS lookup, compute PRS, and fine-map a locus. All in Google Colab, for free.

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

## What are the limitations?

Agentic genomics lowers the barrier to _generating_ analyses. It does not lower the barrier to _evaluating_ them.

<DeckBox class="card-grid s2">

<DeckBox class="card">

### Silent plausible errors

The primary failure mode: results that look correct but are not. One skill returned "all normal" pharmacogenomics for an empty input file.

</DeckBox>

<DeckBox class="card">

### Hallucination

Agents can cite non-existent gene-disease associations, fabricate references, or generate variant annotations that conflate unrelated loci.

</DeckBox>

<DeckBox class="card">

### Equity bias

Agents default to European-ancestry resources. 86% of GWAS data is European. Agentic genomics can automate existing biases at scale.

</DeckBox>

<DeckBox class="card">

### Validation gap

Domain expertise built over years cannot be shortcut by AI. A novice user will not catch the errors an experienced analyst would.

</DeckBox>

</DeckBox>

<DeckBox class="callout warn s2">

**The democratisation is real, but partial.** It expands the capacity to produce; it does not expand the capacity to judge.

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

## Democratising genomics

The infrastructure barrier is gone.
{.big .bright}

<DeckBox class="card-grid">

<DeckBox class="card">

### No HPC

Everything runs in Google Colab on a free tier.

</DeckBox>

<DeckBox class="card">

### No data agreements

Summary statistics are publicly released. No application, no waiting.

</DeckBox>

<DeckBox class="card">

### No bioinformatics team

ClawBio wraps the full pipeline. One command per analysis.

</DeckBox>

<DeckBox class="card">

### No cost

Google Colab is free. ClawBio is MIT-licensed. All databases are public.

</DeckBox>

</DeckBox>

<DeckBox class="callout">

**A researcher in Lima, Kampala, or Dhaka can run the same analyses as one at the Broad Institute. Today.**

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

## Built with the Global South in mind

This workshop builds on research developed with **Prof Segun Fatumo** (Queen Mary University of London / PHURI) around removing the barriers that keep genomics concentrated in wealthy institutions:

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### HPC infrastructure

Replaced by Google Colab. Zero setup, zero cost, runs anywhere with a browser.

</DeckBox>

<DeckBox class="card">

### Data access

Public summary statistics cover most common analyses. No institutional gatekeeping.

</DeckBox>

<DeckBox class="card">

### Training

Open workshops, open materials, open code. Researchers anywhere can run publication-quality analyses.

</DeckBox>

</DeckBox>

<DeckBox class="callout">

**A researcher in Lima, Kampala, or Dhaka can run the same analyses as one at the Broad Institute. Today.**

</DeckBox>

</DeckSlide>

<DeckSlide :n="13" class="section-slide center">

Hands-on
{.big .s4}

# How do I _get started_?

Open Google Colab now
{.big}

</DeckSlide>

<DeckSlide :n="14">

## Today's schedule

| Session                               | What you'll do                                                                                                                                                                  | Time   |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| **Introduction**                      | What is agentic genomics, how ClawBio works, what we will cover today                                                                                                           | 10 min |
| **Session 1: Variant Interpretation** | Annotate a real human genome (the Corpasome). Discover Factor V Leiden, CFTR carrier status, warfarin sensitivity, APOE risk, and haemochromatosis. VEP, ClinVar, gnomAD, CPIC. | 30 min |
| **Session 2: GWAS**                   | Query variants across 9 federated databases. Compute polygenic risk scores. Fine-map a GWAS locus with SuSiE. Explore cross-ancestry differences.                               | 30 min |
| **Q&amp;A**                           | Discussion and questions                                                                                                                                                        | 20 min |

<DeckBox class="callout">

**Requirements:** A Google account and a web browser. Nothing to install. No API keys. No payment.

</DeckBox>

</DeckSlide>

<DeckSlide :n="15">

## Getting started

Open the tutorial materials in a new tab:
{.big .bright}

<DeckBox class="card-grid s2">

<DeckBox class="card">

### Session 1: Variant Interpretation

[docs.clawbio\.ai/tutorials/variant-interpretation-workshop](https://docs.clawbio.ai/tutorials/variant-interpretation-workshop/){.s4}

</DeckBox>

<DeckBox class="card">

### Session 2: GWAS

[docs.clawbio\.ai/tutorials/gwas-workshop](https://docs.clawbio.ai/tutorials/gwas-workshop/){.s4}

</DeckBox>

</DeckBox>

<DeckBox class="callout s5">

**Click the Colab link in the tutorial page** to open the notebook. Then click "Copy to Drive" and follow along.

</DeckBox>

</DeckSlide>

<DeckSlide :n="16">

## Take-home messages

1. **AI makes the mechanical steps faster**, but domain expertise in molecular biology, genetics, and clinical context remains essential.
2. **Pharmacogenomics is saving lives today.** Drug-gene interactions like warfarin/CYP2C9/VKORC1 are implemented in hospitals now.
3. **"We don't know yet" is a valid answer.** Over half of all variants are VUS. Honest uncertainty is a strength, not a weakness.
4. **Cross-ancestry analysis is not optional.** Always check whether findings transfer across populations.
5. **Infrastructure is no longer a barrier.** Google Colab + ClawBio = publication-quality analysis, for free, anywhere.

</DeckSlide>

<DeckSlide :n="17">

## Join the community

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### WhatsApp

Join the group for questions, updates, and future workshops.

[WhatsApp Group](https://chat.whatsapp.com/FInuUxJa00G7Ql3T28kW4I){.s4}
{.s6}

</DeckBox>

<DeckBox class="card">

### Discord

Chat with RoboTerri, share results, and collaborate with other users.

[Discord Server](https://discord.gg/DHpmptyv){.s4}
{.s6}

</DeckBox>

<DeckBox class="card">

### GitHub

Star the repo, open issues, contribute skills. All MIT-licensed.

[ClawBio/ClawBio](https://github.com/ClawBio/ClawBio){.s4}
{.s6}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="18" class="center">

## Resources

| Resource                        | Link                                                                                                                                  |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| ClawBio GitHub                  | [github\.com/ClawBio/ClawBio](https://github.com/ClawBio/ClawBio){.s4}                                                                |
| Documentation                   | [docs.clawbio\.ai](https://docs.clawbio.ai){.s4}                                                                                      |
| Variant Interpretation tutorial | [docs.clawbio\.ai/tutorials/variant-interpretation-workshop](https://docs.clawbio.ai/tutorials/variant-interpretation-workshop/){.s4} |
| GWAS tutorial                   | [docs.clawbio\.ai/tutorials/gwas-workshop](https://docs.clawbio.ai/tutorials/gwas-workshop/){.s4}                                     |
| Corpasome (Zenodo)              | [doi:10.5281/zenodo.19297389](https://doi.org/10.5281/zenodo.19297389){.s4}                                                           |
| WhatsApp group                  | [WhatsApp](https://chat.whatsapp.com/FInuUxJa00G7Ql3T28kW4I){.s4}                                                                     |
| Discord                         | [Discord](https://discord.gg/DHpmptyv){.s4}                                                                                           |

**github\.com/ClawBio/ClawBio**{.green .s7}
{.s8}

</DeckSlide>

</SlideDeck>
