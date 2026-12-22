---
title: Tutorials
description: Step-by-step guides — from AI tool setup to advanced context management and ClawBio skills.
cards1:
  - title: Setup
    details: Get started with AI coding tools — install an agent, connect to a provider, and run your first prompt. (STEP 1 · Beginner · 20 min)
    link: /docs/tutorials/setup
  - title: Penguins analysis
    details: Data analysis with AI assistants — explore a real dataset, write code with suggestions, and produce publication-ready plots. (STEP 2 · Beginner · 30 min)
    link: /docs/tutorials/penguins-analysis
  - title: Journal club slides
    details: Create presentations from papers — feed a PDF to an agent and receive a structured slide deck ready to present. (STEP 3 · Intermediate · 25 min)
    link: /docs/tutorials/journal-club-slides
  - title: Single Cell Portal
    details: Build an interactive scRNA-seq viewer — scaffold a web app that lets users explore dimensionality-reduction plots. (STEP 4 · Intermediate · 30 min)
    link: /docs/tutorials/single-cell-portal
  - title: Context management
    details: Understand context windows and costs — learn how context rot develops and how to use /compact to keep runs cheap and accurate. (STEP 5 · Advanced · 20 min)
    link: /docs/tutorials/context-management
  - title: APM
    details: Dependency manager for AI context — use the Agent Package Manager to declare, version, and inject context modules automatically. (STEP 6 · Advanced · 30 min)
    link: /docs/tutorials/apm
cards2:
  - title: Rules and memory
    details: Create rule files and memory to customise AI agent behaviour across sessions. (Beginner · 10 min)
    link: /docs/tutorials/rules
  - title: GitHub education
    details: Apply for GitHub education benefits and activate Copilot Pro with Claude — free for students. (Beginner · 10 min)
    link: /docs/tutorials/github-education
  - title: Building custom agents
    details: Create specialised AI agents with custom instructions, temperature settings, and tool access. (Intermediate · 20 min)
    link: /docs/tutorials/making-agents
  - title: 'Agents: Local to production'
    details: Build an agent on local Gemma 4 with Google ADK, serve its tools over MCP, and test how behaviour changes when you swap the model. (Intermediate · 2 hours)
    link: /docs/tutorials/agents-local-to-production
  - title: tmux sessions
    details: Run multiple AI coding sessions side-by-side using tmux for parallel workflows. (Intermediate · 10 min)
    link: /docs/tutorials/tmux-sessions
  - title: Telegram bot
    details: Build a small teaching bot that runs ClawBio skills on your machine from a Telegram chat. (Intermediate · 20 min)
    link: /docs/tutorials/telegram-bot
cards3:
  - title: Build one useful, verifiable skill
    details: Inspect and run rnaseq-de, check its evidence, test a failure and scope your own contribution. Includes slides and a team worksheet. (Hands-on workshop · 60 min)
    link: /docs/tutorials/rnaseq-de-workshop
  - title: Run your first skill
    details: Clone the repo, install dependencies, run the PharmGx demo, and understand ClawBio's input-output flow. (STEP 1 · Beginner · 15 min)
    link: /docs/tutorials/run-your-first-skill
  - title: Build a skill
    details: 'Write a complete ClawBio skill from scratch: SKILL.md contract, Python implementation, demo data, and validation. (STEP 2 · Intermediate · 30 min)'
    link: /docs/tutorials/build-a-skill
  - title: Variant interpretation workshop
    details: Annotate a real human genome in Google Colab. Variant annotation, pharmacogenomics, and clinical interpretation. No prior experience required. (STEP 3 · Beginner · 60 min)
    link: /docs/tutorials/variant-interpretation-workshop
  - title: GWAS workshop
    details: Scale from one genome to population-level analysis. GWAS variant lookup across 9 databases, polygenic risk scores, and SuSiE fine-mapping. (STEP 4 · Intermediate · 30 min)
    link: /docs/tutorials/gwas-workshop
  - title: 30x WGS workshop
    details: Explore a real 30x whole-genome sequence. Structural variants, QC metrics, and pharmacogenomics comparison. Goes beyond what SNP arrays can see. (STEP 5 · Intermediate · 40 min)
    link: /docs/tutorials/30x-wgs-workshop
---

<script setup lang="ts">
import { VPFeatures } from 'vitepress/theme-without-fonts'
</script>

# Tutorials

Hands-on guides to get productive with AI coding tools and ClawBio. Each tutorial includes difficulty ratings and time estimates.

## Basics — AI coding tools

<VPFeatures :features="$frontmatter.cards1" />

## Extras — AI coding tools

<VPFeatures :features="$frontmatter.cards2" />

## ClawBio tutorials

<VPFeatures :features="$frontmatter.cards3" />

## Notebooks

Each notebook lives in the repository under `docs/` and runs from a source checkout.

| Tutorial                                                                                                          | What you learn                                |
| ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| [Your first skill](https://github.com/ClawBio/ClawBio/blob/main/docs/tutorial-first-skill.ipynb)                  | Run a skill, read its report and provenance.  |
| [Build a skill](https://github.com/ClawBio/ClawBio/blob/main/docs/tutorial-build-a-skill.ipynb)                   | Write a SKILL.md, a script, a demo and tests. |
| [GWAS workshop](https://github.com/ClawBio/ClawBio/blob/main/docs/tutorial-gwas-workshop.ipynb)                   | Look up variants and build a polygenic score. |
| [Variant interpretation](https://github.com/ClawBio/ClawBio/blob/main/docs/tutorial-variant-interpretation.ipynb) | Annotate and prioritise clinical variants.    |
| [30x WGS workshop](https://github.com/ClawBio/ClawBio/blob/main/docs/workshop-30x-wgs.ipynb)                      | Work with the Corpas 30x reference genome.    |

## Prerequisites

All tutorials assume you have:

- **Python {{ facts.pythonMin }}+** installed
- **Git** installed
- A **GitHub account**
- A terminal / command line

The beginner tutorials cover setup from scratch. Intermediate and advanced tutorials assume you've completed the setup tutorial or the [Hackathon Setup](/tutorials/build-a-skill#hackathon-setup).

## Extra resources

- [Anthropic's Guide to Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents)
- [Claude Code: A Highly Agentic Coding Assistant (DeepLearning.AI)](https://learn.deeplearning.ai/courses/claude-code-a-highly-agentic-coding-assistant)
