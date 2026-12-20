---
title: 'ClawBio rare-disease RNA-seq | Sidra demo'
description: 'Slides: ClawBio rare-disease RNA-seq | Sidra demo.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/sidra-mendelian-rnaseq-2026.css'
</script>

<SlideDeck :total="7" class="cb-deck--sidra-mendelian-rnaseq-2026">

<DeckBox class="footer">

ClawBio `rdoutlier` · v0.1.0 · clawbio\.ai · Use <DeckBox tag="span" class="kbd">←</DeckBox> <DeckBox tag="span" class="kbd">→</DeckBox> to navigate
{.bare}

</DeckBox>

<DeckBox class="disclaimer">

ClawBio is a research and educational tool. Not a medical device. Does not provide clinical diagnoses.
{.bare}

</DeckBox>

<DeckSlide :n="0">

<DeckBox class="label">

For the Sidra Mendelian Team
{.bare}

</DeckBox>

# What if the diagnosis is in the <DeckBox tag="span" class="s1">blood</DeckBox>? {.title-main .s2}

### Genomics England added one blood draw to **5,412**{.s3} rare-disease patients and solved another **6.8%**{.s1}. Sidra and QBB can do it better. The Gulf-ancestry control reference is already in the freezer. {.subtitle .s4}

<DeckBox class="body s7">

Manuel Corpas · Sidra Medicine · 6 May 2026
{.s5}

Source: medRxiv 2026.03.19.26348811 · Genomics England 100,000 Genomes Project
{.s6}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="label">

The Source Paper
{.bare}

</DeckBox>

## 5,412 individuals. Blood RNA-seq. <DeckBox tag="span" class="em">+15 confirmed candidate diagnoses</DeckBox> from RNA outliers alone. {.title}

### Genomics England, March 2026. Already-WGS-ed rare-disease participants from the 100,000 Genomes Project, blood PAXgene RNA-seq, OUTRIDER + FRASER2 via the DROP pipeline. {.subtitle}

<DeckBox class="grid-3">

<DeckBox class="card">

<DeckBox class="num">

5,412
{.bare}

</DeckBox>

<DeckBox class="lbl">

individuals sequenced
{.bare}

</DeckBox>

<DeckBox class="desc">

Whole-blood RNA-seq, paired with WGS in the Genomics England 100,000 Genomes Project.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="num blue">

20%
{.bare}

</DeckBox>

<DeckBox class="lbl">

at least one outlier event
{.bare}

</DeckBox>

<DeckBox class="desc">

In a disorder-relevant gene. Triaged down to clinical-grade candidates.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="num yellow">

6\.8%
{.bare}

</DeckBox>

<DeckBox class="lbl">

cohort confirmed diagnostic rate
{.bare}

</DeckBox>

<DeckBox class="desc">

Highest in dysmorphic / congenital (16.5%), skeletal (13.1%), neurodevelopmental (11.4%).
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="callout">

<DeckBox class="title">

Why this matters
{.bare}

</DeckBox>

A meaningful chunk of WGS-negative rare-disease patients can be solved by adding a single blood draw. The pipeline is open source. The bottleneck is having the right control reference and clinical workflow.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="label">

The Diagnostic Principle
{.bare}

</DeckBox>

## For every gene, ask: <DeckBox tag="span" class="em">does the patient look like the controls?</DeckBox> {.title}

<DeckBox class="body s8">

- Quantify expression for every gene in every sample (counts → CPM → log2)
- For each gene, learn what "normal" looks like across a control reference panel (median, dispersion)
- Score each patient gene as outlier (modified z-score, or autoencoder residual in OUTRIDER)
- Filter to dosage-sensitive disease genes (ClinGen haploinsufficient, PanelApp)
- Rank, hand to MDT, correlate with phenotype and WGS variants
  {.tight}

</DeckBox>

<DeckBox class="callout s10">

<DeckBox class="title s9">

The ClawBio skill
{.bare}

</DeckBox>

Implements the diagnostic principle in \~250 lines of Python. Production-grade swap to OUTRIDER + FRASER2 (DROP pipeline) is a configuration change, not a rewrite. Same I/O contract.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

<DeckBox class="label">

Live Demo
{.bare}

</DeckBox>

## One command. <DeckBox tag="span" class="em">End-to-end in seconds.</DeckBox> {.title}

### 100 synthetic Gulf-ancestry control samples + 2 cases with injected outliers (FBN1 collapse in CASE-001, NF1 elevation in CASE-002), 200 genes screened. {.subtitle}

<DeckBox class="terminal">

&#8203;<DeckBox tag="span" class="comment">$</DeckBox> <DeckBox tag="span" class="prompt">python clawbio.py run rdoutlier --demo</DeckBox>\
\
&#8203;<DeckBox tag="span" class="comment"># Generating synthetic cohort: 100 controls + 2 cases · 200 genes</DeckBox>\
&#8203;<DeckBox tag="span" class="comment"># Library-size normalising, computing per-gene robust statistics</DeckBox>\
&#8203;<DeckBox tag="span" class="comment"># Scoring case samples against control reference panel</DeckBox>\
&#8203;<DeckBox tag="span" class="comment"># Filtering against ClinGen haploinsufficient panel (50 genes)</DeckBox>\
\
&#123;\
&#8203;<DeckBox tag="span" class="warn">"cases"</DeckBox>: 2,\
&#8203;<DeckBox tag="span" class="warn">"controls"</DeckBox>: 100,\
&#8203;<DeckBox tag="span" class="warn">"genes\_screened"</DeckBox>: 200,\
&#8203;<DeckBox tag="span" class="warn">"z\_threshold"</DeckBox>: 3.0,\
&#8203;<DeckBox tag="span" class="warn">"outlier\_events"</DeckBox>: 5,\
&#8203;<DeckBox tag="span" class="warn">"panel\_outlier\_events"</DeckBox>: <DeckBox tag="span" class="ok">3</DeckBox>,\
&#8203;<DeckBox tag="span" class="warn">"cases\_with\_panel\_hit"</DeckBox>: <DeckBox tag="span" class="ok">2</DeckBox>\
&#125;\
\
Report: rdoutlier\_report/report.md <DeckBox tag="span" class="ok">\[OK\]</DeckBox>
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="label">

Result
{.bare}

</DeckBox>

## Both injected outliers detected. <DeckBox tag="span" class="em">Background gene noise filtered out.</DeckBox> {.title}

<DeckBox class="howread">

**How to read:** rows are top outlier genes, columns are case samples. Red = case sample over-expressed vs control panel. Blue = case sample under-expressed. Magnitude = modified z-score against the 100-control reference.
{.bare}

</DeckBox>

<DeckBox class="heatmap-wrap">

![Per-case z-score heatmap](/docs/presentations/sidra-mendelian-rnaseq-2026/media/c02eddec37.png)
{.bare}

<DeckBox class="legend">

**CASE-001 · FBN1 down (z = -18.6)**\
&#8203;<DeckBox tag="span" class="muted">Consistent with Marfan syndrome. LoF / haploinsufficiency. Reflex to WGS variant review in FBN1.</DeckBox>

**CASE-002 · NF1 up (z = +9.0)**\
&#8203;<DeckBox tag="span" class="muted">Atypical direction. Plausible loss-of-regulation, allele-specific expression, or dominant-negative. Requires VUS workup.</DeckBox>
{.s11}

&#8203;<DeckBox tag="span" class="tag warn">SMC1A weak</DeckBox> <DeckBox tag="span" class="tag">2 background</DeckBox>\
&#8203;<DeckBox tag="span" class="muted s12">Off-panel and weak panel signals correctly de-prioritised.</DeckBox>
{.s11}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="label">

Demo → Production
{.bare}

</DeckBox>

## Same skill. <DeckBox tag="span" class="em">Swap the components.</DeckBox> {.title}

### The skill's I/O contract does not change between today's demo and tomorrow's clinical-grade pipeline. Each cell below is a configuration choice, not a rewrite. {.subtitle}

| Component             | Demo (today)                         | Sidra production                                       |
| --------------------- | ------------------------------------ | ------------------------------------------------------ |
| Reference cohort      | 100 synthetic samples {.demo}        | QBB n ≈ 12K PAXgene blood, ancestry-matched {.prod}    |
| Cases                 | 2 synthetic {.demo}                  | Sidra paediatric WGS-negative referrals {.prod}        |
| Aligner + quantifier  | none (counts in directly) {.demo}    | STAR + featureCounts on existing SLURM {.prod}         |
| Outlier algorithm     | per-gene robust z-score {.demo}      | OUTRIDER autoencoder + FRASER2 splicing (DROP) {.prod} |
| Disease panel         | 50 ClinGen haploinsufficient {.demo} | ClinGen + Genomics England PanelApp {.prod}            |
| Reproducibility       | bundle auto-emitted {.demo}          | Same bundle, attached to MDT report {.prod}            |
| Return-of-result loop | report.md {.demo}                    | Sidra MDT reflex from WGS-negative referrals {.prod}   |
| Governance            | local-only, no network {.demo}       | Compatible with Sidra secure environment {.prod}       |
| {.cmp}                |

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="label">

Honest Limits
{.bare}

</DeckBox>

## What we will not pretend. {.title}

<DeckBox class="body s13">

&#8203;<DeckBox tag="span" class="tag warn">IRB</DeckBox> Existing QBB consents likely do not cover use as controls for Sidra clinical cases. New protocol or umbrella amendment required. **Rate-limiting step, not the compute.**

&#8203;<DeckBox tag="span" class="tag warn">Tissue ceiling</DeckBox> Blood expresses \~70% of disease genes. Conditions with brain-, muscle-, liver-restricted expression are missed. The pilot does not claim to replace tissue biopsies.

&#8203;<DeckBox tag="span" class="tag warn">Algorithm gap</DeckBox> Today's demo uses robust z-scoring (the diagnostic principle, runnable in seconds). Clinical-grade calls require the full DROP pipeline with confounder correction. Both are open source. The swap is configuration, not research.

&#8203;<DeckBox tag="span" class="tag red">Off-target outliers</DeckBox> \~0.5 false-positive outliers per case at z ≥ 3 with 200 genes screened. Disease-panel filter removes most; MDT review handles the rest. Same constraint as the GE NGRL paper.

</DeckBox>

</DeckSlide>

</SlideDeck>
