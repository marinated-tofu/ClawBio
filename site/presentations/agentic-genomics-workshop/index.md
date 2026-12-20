---
title: 'Agentic Genomics Workshop | ClawBio'
description: 'Slides: Agentic Genomics Workshop | ClawBio.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/agentic-genomics-workshop.css'
</script>

<SlideDeck :total="25" class="cb-deck--agentic-genomics-workshop">

<DeckSlide :n="0" class="title-slide center">

<DeckBox class="title-badge">

![ClawBio logo](/docs/assets/clawbio-logo.jpeg)ClawBio Workshop
{.bare}

</DeckBox>

# Agentic _Genomics_

Leverage the power of AI in genomics
{.big}

Dr Manuel Corpas · University of Westminster · 2026

</DeckSlide>

<DeckSlide :n="1" class="section-slide center">

Part 1
{.big .s1}

# What is _ClawBio_?

</DeckSlide>

<DeckSlide :n="2">

## ClawBio in one sentence

An open-source toolkit of AI agent skills for genomic analysis.
{.big .bright}

You give it genetic data. It runs the right analysis. You get a structured report.

<DeckBox class="stats s2">

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">39+</DeckBox><DeckBox tag="span" class="label">bioinformatics skills</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">488+</DeckBox><DeckBox tag="span" class="label">GitHub stars</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">13</DeckBox><DeckBox tag="span" class="label">contributors</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">0</DeckBox><DeckBox tag="span" class="label">cost</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

## The problem ClawBio solves

<DeckBox class="compare">

<DeckBox class="compare-col old">

### Without ClawBio {.red}

- Download VEP, configure databases, debug dependencies
- Submit variants to web APIs one by one
- Parse raw JSON output by hand
- Cross-reference ClinVar, gnomAD, CPIC separately
- AI chatbots invent gene-drug associations

**Hours to days per genome**{.red}

</DeckBox>

<DeckBox class="compare-col new">

### With ClawBio {.green}

- One command runs the full pipeline
- Built-in demo data for every skill
- Structured reports in markdown and JSON
- Grounded in CPIC, ClinVar, gnomAD
- All processing is local: your data never leaves

**Minutes per analysis**{.green}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

## How a skill works

<DeckBox class="pipeline">

<DeckBox class="pipeline-step">

SKILL.md
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

Python script
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step">

Demo data
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

Report
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card-grid s2">

<DeckBox class="card">

### SKILL.md

The contract. Defines inputs, outputs, domain decisions, safety rules. The AI reads this; it never overrides it.

</DeckBox>

<DeckBox class="card">

### Python script

The implementation. Runs the pipeline, writes structured output. All processing is local.

</DeckBox>

<DeckBox class="card">

### Demo data

Synthetic test data with every skill. Run a demo instantly without real patient data.

</DeckBox>

<DeckBox class="card">

### Report

Markdown + JSON. Human-readable and machine-parseable. Includes disclaimers and provenance.

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="5" class="section-slide center">

Part 2
{.big .s1}

# Variant _Interpretation_

From a single genome to clinical findings
{.big}

</DeckSlide>

<DeckSlide :n="6">

## The annotation pipeline

<DeckBox class="pipeline">

<DeckBox class="pipeline-step active-step">

Your variants (VCF)
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

Ensembl VEP
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

ClinVar
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

gnomAD
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

Report
{.bare}

</DeckBox>

</DeckBox>

| Database        | What it tells you                                             |
| --------------- | ------------------------------------------------------------- |
| **Ensembl VEP** | What gene is affected? Missense, synonymous, frameshift?      |
| **ClinVar**     | Has this variant been seen in patients? Pathogenic or benign? |
| **gnomAD**      | How common is it across 76,000+ genomes?                      |
| **CPIC**        | Does it affect drug metabolism? Which drugs?                  |
| {.s2}           |

</DeckSlide>

<DeckSlide :n="7">

## ACMG classification

The American College of Medical Genetics uses five categories:

| Category              | What it means                             | Clinical action                      |
| --------------------- | ----------------------------------------- | ------------------------------------ |
| **Pathogenic**        | Causes or strongly contributes to disease | Report. Genetic counselling.         |
| **Likely pathogenic** | Strong evidence, not conclusive           | Report with caveat.                  |
| **VUS**               | Not enough evidence                       | Not acted upon. May be reclassified. |
| **Likely benign**     | Probably harmless                         | Usually not reported.                |
| **Benign**            | Definitively harmless                     | Not reported.                        |

<DeckBox class="callout warn">

**More than half of all known variants are VUS.** "We don't know yet" is often the most honest answer.

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

## The Corpasome: a real open genome

In 2013, Manuel Corpas published his genome under **CC0 public domain**. Real findings you will discover:

| Variant     | Gene                 | Clinical meaning                   |
| ----------- | -------------------- | ---------------------------------- |
| rs6025      | F5 (Factor V Leiden) | 3-8x increased blood clotting risk |
| rs1800562   | HFE (C282Y)          | Carrier for haemochromatosis       |
| rs113993960 | CFTR (deltaF508)     | Carrier for cystic fibrosis        |
| rs9923231   | VKORC1               | Warfarin: AVOID standard dose      |
| rs429358    | APOE                 | Elevated Alzheimer's risk (e3/e4)  |

</DeckSlide>

<DeckSlide :n="9">

## Pharmacogenomics: drugs meet DNA

| Gene                | Drugs affected                      | Risk                                                |
| ------------------- | ----------------------------------- | --------------------------------------------------- |
| **CYP2D6**          | Codeine, tamoxifen, antidepressants | Poor metabolisers get zero pain relief from codeine |
| **CYP2C19**         | Clopidogrel (blood thinner)         | Drug not activated; stroke risk unchanged           |
| **CYP2C9 + VKORC1** | Warfarin                            | Wrong dose causes bleeding or clots                 |
| **DPYD**            | 5-fluorouracil (chemo)              | Standard dose can be fatal                          |

<DeckBox class="callout danger">

**The Corpasome needs a significantly lower warfarin dose than standard.** Without genetic testing, a doctor might prescribe a dose that causes a haemorrhage.

</DeckBox>

</DeckSlide>

<DeckSlide :n="10" class="section-slide center">

Part 3
{.big .s1}

# Agentic _GWAS_

From one genome to population-level analysis
{.big}

</DeckSlide>

<DeckSlide :n="11">

## GWAS in one slide

Test every variant for association with a trait across thousands of people.
{.big .bright}

<DeckBox class="stats s2">

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">6,000+</DeckBox><DeckBox tag="span" class="label">published GWAS</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">500M+</DeckBox><DeckBox tag="span" class="label">participants</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">90,000+</DeckBox><DeckBox tag="span" class="label">trait associations</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num s3">86%</DeckBox><DeckBox tag="span" class="label">European ancestry</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

Summary statistics are **public, free**, and sufficient for PRS, meta-analysis, and fine-mapping. No HPC needed.

</DeckSlide>

<DeckSlide :n="12">

## Three GWAS skills, one pipeline

<DeckBox class="pipeline">

<DeckBox class="pipeline-step active-step">

GWAS Lookup
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

PRS Calculator
{.bare}

</DeckBox>

<DeckBox class="pipeline-arrow">

→
{.bare}

</DeckBox>

<DeckBox class="pipeline-step active-step">

Fine-Mapping
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### GWAS Lookup

Query 9 databases in parallel: GWAS Catalog, Open Targets, UKB, FinnGen, Biobank Japan, GTEx, eQTL Catalogue.

</DeckBox>

<DeckBox class="card">

### PRS Calculator

Compute polygenic risk scores from 23andMe/AncestryDNA data using 3,000+ PGS Catalog scores.

</DeckBox>

<DeckBox class="card">

### Fine-Mapping

SuSiE credible sets to identify causal variants from summary statistics. No individual data needed.

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

## Cross-ancestry: the equity gap in GWAS

<DeckBox class="compare">

<DeckBox class="compare-col old">

### The problem {.red}

- 86% of GWAS participants are European
- PRS lose up to 80% accuracy in non-European populations
- Risk of widening health disparities

</DeckBox>

<DeckBox class="compare-col new">

### What ClawBio does {.green}

- Queries UKB, FinnGen, **and Biobank Japan** in one call
- Flags allele frequency differences across populations
- MVP is the most diverse GWAS cohort: 33% non-European

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="14" class="section-slide center">

Part 4
{.big .s1}

# 30x _Whole-Genome_ Sequencing

The same genome at full resolution
{.big}

</DeckSlide>

<DeckSlide :n="15">

## SNP array vs whole-genome sequencing

|                          | SNP Array (\~600K)     | 30x WGS    |
| ------------------------ | ---------------------- | ---------- |
| **SNPs**                 | \~600,000              | 3,716,648  |
| **Indels**               | 0                      | 912,009    |
| **Structural variants**  | 0                      | 8,925      |
| **Copy number variants** | 0                      | 1,387      |
| **Coverage**             | Pre-selected positions | Every base |

SNP arrays answer pre-defined questions. WGS lets you ask questions you did not know to ask.

</DeckSlide>

<DeckSlide :n="16">

## Structural variants: the hidden layer

| Type    | What happens                           | Count |
| ------- | -------------------------------------- | ----- |
| **DEL** | DNA segment missing                    | 5,854 |
| **BND** | Translocation or complex rearrangement | 1,413 |
| **DUP** | Segment copied (alters gene dosage)    | 778   |
| **INV** | Segment flipped in orientation         | 673   |
| **INS** | New DNA inserted (mobile elements)     | 207   |

Structural variants cause an estimated **20% of rare genetic disease** but are invisible to SNP arrays.

</DeckSlide>

<DeckSlide :n="17">

## QC metrics: is this genome trustworthy?

| Metric            | Expected | This genome | What it tells you                          |
| ----------------- | -------- | ----------- | ------------------------------------------ |
| **Ti/Tv ratio**   | \~2.0    | 2.03        | Below 2.0 suggests errors or contamination |
| **Het/Hom ratio** | 1.5-1.7  | 1.63        | Outside range may indicate contamination   |
| **Total SNPs**    | 3.5-4.5M | 3,716,648   | Too few = low coverage; too many = errors  |

<DeckBox class="callout">

**Always check QC before interpreting.** These three numbers tell you immediately whether the data is trustworthy.

</DeckBox>

</DeckSlide>

<DeckSlide :n="18" class="section-slide center">

Part 5
{.big .s1}

# Equity in _Genomics_

Whose genomes are studied? Whose are left out?
{.big}

</DeckSlide>

<DeckSlide :n="19">

## The numbers

- **86%** of GWAS participants are of European ancestry
- Databases have **30x more** BRCA variant data for Europeans than other populations
- Polygenic risk scores lose up to **80% accuracy** in non-European populations
- A variant classified as "benign" may simply be **unstudied** in the relevant population

<DeckBox class="callout danger">

**AI amplifies this.** Models trained on biased data produce biased results. Every analysis should acknowledge which populations the reference data represents.

</DeckBox>

</DeckSlide>

<DeckSlide :n="20">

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

<DeckSlide :n="21" class="section-slide center">

Part 6
{.big .s1}

# Hands-on _Practical_

Open Google Colab now
{.big}

</DeckSlide>

<DeckSlide :n="22">

## Workshop schedule

| Session                               | What you'll do                                                                             | Time   |
| ------------------------------------- | ------------------------------------------------------------------------------------------ | ------ |
| **Setup**                             | Install ClawBio in Colab (one click)                                                       | 2 min  |
| **Session 1: Variant Interpretation** | Annotate 21 clinical variants from a real genome. VEP, ClinVar, gnomAD, CPIC.              | 25 min |
| **Session 2: GWAS**                   | Query rs7903146 across 9 databases. Compute PRS for 6 traits. Fine-map a locus with SuSiE. | 25 min |
| **Session 3: 30x WGS**                | Explore structural variants, QC metrics, and WGS vs SNP chip comparison.                   | 25 min |
| **Q&amp;A**                           | Discussion and questions                                                                   | 15 min |

<DeckBox class="callout">

**Requirements:** A Google account and a web browser. Nothing to install. No API keys. No payment.

</DeckBox>

</DeckSlide>

<DeckSlide :n="23">

## Take-home messages

1. **AI makes the mechanical steps faster**, but domain expertise in molecular biology, genetics, and clinical context remains essential.
2. **Pharmacogenomics is saving lives today.** Drug-gene interactions like warfarin/CYP2C9/VKORC1 are implemented in hospitals now.
3. **"We don't know yet" is a valid answer.** Over half of all variants are VUS. Honest uncertainty is a strength, not a weakness.
4. **Cross-ancestry analysis is not optional.** Always check whether findings transfer across populations.
5. **Infrastructure is no longer a barrier.** Google Colab + ClawBio = publication-quality analysis, for free, anywhere.

</DeckSlide>

<DeckSlide :n="24" class="center">

## Resources

| Resource                        | Link                                                                                                                                  |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| ClawBio GitHub                  | [github\.com/ClawBio/ClawBio](https://github.com/ClawBio/ClawBio){.s1}                                                                |
| Documentation                   | [docs.clawbio\.ai](https://docs.clawbio.ai){.s1}                                                                                      |
| Variant Interpretation tutorial | [docs.clawbio\.ai/tutorials/variant-interpretation-workshop](https://docs.clawbio.ai/tutorials/variant-interpretation-workshop/){.s1} |
| GWAS tutorial                   | [docs.clawbio\.ai/tutorials/gwas-workshop](https://docs.clawbio.ai/tutorials/gwas-workshop/){.s1}                                     |
| 30x WGS tutorial                | [docs.clawbio\.ai/tutorials/30x-wgs-workshop](https://docs.clawbio.ai/tutorials/30x-wgs-workshop/){.s1}                               |
| Corpasome (Zenodo)              | [doi:10.5281/zenodo.19297389](https://doi.org/10.5281/zenodo.19297389){.s1}                                                           |

**github\.com/ClawBio/ClawBio**{.green .s4}
{.s5}

</DeckSlide>

</SlideDeck>
