---
title: 'Agentic Genomics: From Pipeline Automation to Autonomous Validation — Manuel Corpas'
description: 'Slides: Agentic Genomics: From Pipeline Automation to Autonomous Validation — Manuel Corpas.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/kcl-scgg-agentic-genomics-2026.css'
</script>

<SlideDeck :total="18" class="cb-deck--kcl-scgg-agentic-genomics-2026">

<DeckSlide :n="0" class="title-slide">

# Agentic Genomics: From Pipeline Automation to <DeckBox tag="span" class="green">Autonomous Validation</DeckBox>

<DeckBox class="author">

Manuel Corpas
{.bare}

</DeckBox>

<DeckBox class="meta">

Senior Lecturer, Research Centre for Optimal Health, University of Westminster\
MSc AI + Digital Health Course Director · Creator of ClawBio\
SCGG Away Day · King's College London · 15 April 2026
{.bare}

</DeckBox>

<DeckBox class="notes">

Thank you. I'm Manuel Corpas, Senior Lecturer at Westminster and creator of ClawBio, an open-source library of agentic AI skills for bioinformatics. Today I want to make a narrower claim than "AI changes genomics". My claim is that for some genomic analyses, orchestration is becoming cheap enough that validation is becoming the binding constraint. I'm going to show you what this looks like on real data from the genomes of my own family, and propose a falsifiable validation framework I think this department could help build. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="section-label">

The problem
{.bare}

</DeckBox>

## I Had a Folder. I Didn't Remember Which Was Who.

<DeckBox class="two-col content">

<DeckBox>

![PT00001A-PT00010A folder listing](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/1800fd1460.png){.s1}
{.bare}

10 WGS genomes sitting untouched for 2 years.
{.small .center .s2}

</DeckBox>

<DeckBox>

- I knew <DeckBox tag="span" class="green">my genome</DeckBox>, my <DeckBox tag="span" class="orange">father</DeckBox>, my <DeckBox tag="span" class="purple">mother</DeckBox>, and my <DeckBox tag="span" class="red">sister</DeckBox> were in there
- I had <DeckBox tag="span" class="accent">another reference sample of my own</DeckBox> (30x Dante Labs)
- I asked the agent: _"can you tell me which is which?"_
- &#8203;<DeckBox tag="span" class="muted">Within a constrained bioinformatics environment. No scripts. No flags.</DeckBox>

The agent <DeckBox tag="span" class="green">downloaded KING</DeckBox>,\
inspected each folder,\
ran a kinship analysis,\
and <DeckBox tag="span" class="green">gave me the answer with confidence scores</DeckBox>.
{.gap .s3}

No genome assembly wrangling. No install debugging. No format conversions. No hand-holding.
{.gap .small}

</DeckBox>

</DeckBox>

<DeckBox class="notes">

This is where this talk started. I had a folder on my external drive with 10 whole genomes. I hadn't touched it in two years. I knew four of those samples were my family, me, my dad, my mum, and my sister, but I didn't remember which PT ID was which. The other six were from other pilot study participants from the company I was involved in, Cambridge Precision Medicine. I asked the agent to resolve identity within a constrained bioinformatics environment. It downloaded KING, inspected the contents of each folder, figured out the genome assembly, ran a kinship analysis, and came back with the correct family structure with confidence scores. I didn't have to worry about installation, configuration, reference genome version, or any of the usual bioinformatics overhead. That is agentic genomics. That is the shift I want to talk about today. TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="section-label">

Definition
{.bare}

</DeckBox>

## What I Mean by "Agentic Genomics"

<DeckBox class="content">

Autonomous agents making <DeckBox tag="span" class="orange">runtime decisions</DeckBox>\
inside <DeckBox tag="span" class="accent">domain-constrained skill libraries</DeckBox>.
{.center .s4}

<DeckBox class="two-col s7">

<DeckBox class="card s5">

### Pipeline {.muted}

Fixed DAG, pre-specified.\
Every step known before execution.

</DeckBox>

<DeckBox class="card s6">

### Agent {.green}

Runtime decision points under constraints.\
Steps chosen during execution.

</DeckBox>

</DeckBox>

Example: the agent chose KING over PLINK for kinship because it inspected the VCF headers, found no PLINK-compatible .bed files, and selected the tool that could work directly on VCF input. A static pipeline cannot make that decision.
{.gap .small .center .muted .s8}

Corpas, Fatumo &amp; Guio. _Cell Genomics_ (in revision, 2026)
{.gap .small .center .muted .s7}

</DeckBox>

<DeckBox class="notes">

Precise definition. Agentic genomics is autonomous agents making runtime decisions inside domain-constrained skill libraries. The key distinction is operational: a pipeline is a fixed DAG where every step is pre-specified. An agent has runtime decision points under constraints. Here is a concrete example: when I asked the agent to resolve sample identity, it inspected the VCF headers, found no PLINK-compatible .bed files, and chose KING because KING can work directly on VCF input. A static pipeline cannot make that decision. That is what "runtime" means in practice. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

<DeckBox class="section-label">

The Library
{.bare}

</DeckBox>

## 🦖 ClawBio

### Open-source bioinformatics infrastructure for agentic analysis

<DeckBox class="stat-grid s10">

<DeckBox class="stat">

<DeckBox class="num s9">

🔒
{.bare}

</DeckBox>

<DeckBox class="label">

Constrained\
skill library
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s9">

⚙️
{.bare}

</DeckBox>

<DeckBox class="label">

Runtime\
planning
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s9">

💻
{.bare}

</DeckBox>

<DeckBox class="label">

Local-first\
execution
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s9">

📜
{.bare}

</DeckBox>

<DeckBox class="label">

Full execution\
provenance log
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s9">

✅
{.bare}

</DeckBox>

<DeckBox class="label">

Validation\
hooks
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

Genetic data <DeckBox tag="span" class="green">never leaves your machine</DeckBox>. 48 skills, 16+ contributors, fully open source.
{.gap .center}

The key properties for this talk are the <DeckBox tag="span" class="accent">provenance log</DeckBox> and <DeckBox tag="span" class="accent">validation hooks</DeckBox>. Without those, none of the results I show would be auditable.
{.gap .small .center .muted}

<DeckBox class="s15">

![QR to github.com/ClawBio/ClawBio](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/23ea191543.png){.s11}
{.bare}

<DeckBox class="s14">

Scan to open the repo
{.small .s12}

github\.com/ClawBio/ClawBio
{.small .s13}

docs.clawbio\.ai
{.small .s13}

</DeckBox>

</DeckBox>

Corpas M. _Bioinformatics_ (in revision, 2026)
{.gap .small .center .muted .s16}

<DeckBox class="notes">

ClawBio is the library I'll demo from. It is designed as infrastructure for science, not a product. Five properties matter: a constrained skill library so the agent cannot do arbitrary things; runtime planning so it chooses tools at execution time; local-first execution so genetic data never leaves your machine; a full provenance log so every step is auditable; and validation hooks so outputs can be checked automatically. 48 skills, 16+ contributors, fully open source. The key properties for this talk are the provenance log and validation hooks. Without those, none of the results I show would be auditable. TIMING: 0.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="section-label">

Stat Gen Toolkit
{.bare}

</DeckBox>

## Skills <DeckBox tag="span" class="green">Relevant to This Room</DeckBox>

<DeckBox class="content">

How skills compose in a single conversation:
{.center .small .muted .s17}

<DeckBox class="four-col">

<DeckBox class="card s6">

<DeckBox class="emoji">

👪
{.bare}

</DeckBox>

### Kinship check {.green}

KING-robust on chr22. Verify family structure before analysis.

</DeckBox>

<DeckBox class="card s18">

<DeckBox class="emoji">

🌍
{.bare}

</DeckBox>

### Ancestry check {.accent}

PCA against SGDP/1KG. Flag cross-ancestry samples.

</DeckBox>

<DeckBox class="card s19">

<DeckBox class="emoji">

🎯
{.bare}

</DeckBox>

### PRS scoring {.orange}

PGS Catalog scores against 1KG EUR reference distribution.

</DeckBox>

<DeckBox class="card s20">

<DeckBox class="emoji">

✅
{.bare}

</DeckBox>

### Concordance check {.purple}

Compare against prior published results or orthogonal methods.

</DeckBox>

</DeckBox>

48 skills on shelf today. The chain above is what this talk demonstrates.
{.gap .small .center .muted .s21}

<DeckBox class="s24">

Built by <DeckBox tag="span" class="green">16+ open-source contributors</DeckBox> across 4 continents.
{.small .s22}

![ClawBio contributors](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/7f009aab5f.png){.s23}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Rather than listing all 48 skills, let me show you the chain this talk demonstrates. Kinship check first: verify sample identity before doing anything else. Then ancestry check: flag cross-ancestry samples. Then PRS scoring against a reference distribution. Then concordance: compare against prior published results. That chain, from raw VCFs to validated percentiles, is what you are about to see. TIMING: 0.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="section-label">

Case Study
{.bare}

</DeckBox>

## Let Me Show You on <DeckBox tag="span" class="green">Real Data</DeckBox>

<DeckBox class="content center">

My family has been part of an open-access pilot WGS cohort for 15 years.

The raw data: <DeckBox tag="span" class="accent">10 whole genomes</DeckBox> on an external drive. Sentieon Haplotyper, GRCh37, \~170MB VCF each.
{.gap}

But which sample is which person? The VCFs are labelled `PT00001A` through `PT00010A`.
{.gap}

The point of using my family data here is <DeckBox tag="span" class="accent">transparency</DeckBox>, not generalisability.\
This is not yet a general result. It is a controlled demonstration that suggests where systematic evaluation should go next.
{.gap .small .muted}

<DeckBox class="gap s26">

&#8203;<DeckBox tag="span" class="green">Ethics</DeckBox>: UNIR <DeckBox tag="span" class="val">PI:029/2020</DeckBox> (2021), open-access CC0 · <DeckBox tag="span" class="muted">prior publications:</DeckBox> <DeckBox tag="span" class="accent">Front Genet 2021</DeckBox>, <DeckBox tag="span" class="accent">BMC Med Genomics 2022</DeckBox>
{.s25}

</DeckBox>

</DeckBox>

<DeckBox class="notes">

I've got a family who has been part of an open-access pilot WGS cohort for over a decade, the Corpasome project, published under CC0. I have 10 whole genomes on an external drive right now, but they are labelled PT00001A through PT00010A with no metadata. The point of using my family data here is transparency, not generalisability. This is not yet a general result. It is a controlled demonstration that suggests where systematic evaluation should go next. The point is not that this analysis is impossible without agents. It is that the cost of doing it correctly, with full validation, drops enough that we can afford to do it routinely. Before I run any polygenic scoring, I want the agent to verify the family structure. Validation first, analysis second. TIMING: 0.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="section-label">

Step 1: Validation
{.bare}

</DeckBox>

## Family Verified by <DeckBox tag="span" class="green">KING-Robust Kinship</DeckBox>

<DeckBox class="content center">

![family_pedigree_kinship.png](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/8089cc4f97.png){.s27}
{.bare}

<DeckBox class="gap s28">

<DeckBox class="card">

### Father {.orange}

PT00007A\
φ = 0.227

</DeckBox>

<DeckBox class="card">

### Mother {.purple}

PT00008A\
φ = 0.220

</DeckBox>

<DeckBox class="card">

### Sister {.red}

PT00009A\
φ = 0.261

</DeckBox>

<DeckBox class="card">

### Wife {.accent}

PT00004A (British)\
φ = -0.014

</DeckBox>

</DeckBox>

Parents unrelated to each other (φ = -0.020). PT00003A flagged as likely different ancestry (φ consistently negative).
{.gap .small}

</DeckBox>

<DeckBox class="notes">

The agent computed KING-robust kinship coefficients for every pair of samples in my cohort on chr22 alone. Chr22 is adequate for kinship because KING needs only a few thousand common variants to estimate relatedness coefficients; chr22 provides roughly 10,000, well above the minimum for first-degree resolution. It correctly identified my father, mother, sister, and confirmed my wife is unrelated. The parents are unrelated to each other, as expected. And it flagged one sample, PT00003A, as having consistently negative kinship with everyone, a hallmark of different ancestry, because KING returns negative values across population boundaries. The result here is correct relational reconstruction under a logged execution trace. TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

<DeckBox class="section-label">

Family PRS — Khera 2018
{.bare}

</DeckBox>

## 5 Genome-Wide PGS · <DeckBox tag="span" class="green">Family vs 1KG EUR</DeckBox>

<DeckBox class="content center">

![Khera family PRS percentiles on 1KG EUR](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/0a415401ca.png){.s27}
{.bare}

Khera 2018 genome-wide PGS (CAD: 6.6M variants) · 1KG EUR (n=498, CEU/GBR/IBS/FIN/TSI) · 7.5 min local compute
{.gap .small .muted .center}

</DeckBox>

<DeckBox class="notes">

Five genome-wide PGS from Khera 2018, scored on my whole family WGS plus a 498-sample 1000 Genomes EUR reference. I should note that 1KG EUR is a convenience reference, not the definitive one. It is adequate for a methodological demonstration, but the percentiles are reference-relative and ancestry-sensitive. A larger, ancestry-matched reference would tighten these estimates. Each panel is one trait; vertical lines show family member positions. The most notable pattern is in the top-left panel, which is what the next slide drills into. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="section-label">

Drill-down
{.bare}

</DeckBox>

## Coronary Artery Disease: <DeckBox tag="span" class="green">Maternal Line, Top Decile</DeckBox>

<DeckBox class="content center">

![CAD focused distribution](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/4f1b1ce914.png){.s29}
{.bare}

&#8203;<DeckBox tag="span" class="orange">Mother</DeckBox> 99th · <DeckBox tag="span" class="red">Sister</DeckBox> 97th · <DeckBox tag="span" class="green">Manuel</DeckBox> 94th · Father 52nd · <DeckBox tag="span" class="accent">Wife</DeckBox> 13th
{.gap .small .s30}

Three family members cluster at the upper end of the reference distribution. Father at the median. Wife (unrelated, British) at 13th.\
&#8203;<DeckBox tag="span" class="green">100% rank concordance</DeckBox> <DeckBox tag="span" class="muted">(20/20 family-score comparisons vs 2022 benchmark).</DeckBox>\
&#8203;<DeckBox tag="span" class="muted">Methodological demonstration, not clinical interpretation. Percentiles are reference-relative and ancestry-sensitive.</DeckBox>
{.small .muted .s31}

</DeckBox>

<DeckBox class="notes">

Drill-down on CAD. Mother is at the 99th percentile. Sister 97th. I am 94th. Father at the median, 52nd. Wife, unrelated and British, 13th. Three family members cluster at the upper end of the reference distribution for the same trait, all on the maternal side. This is consistent with familial aggregation under this scoring framework, but the important point here is not the trait story. It is that the agent recovered a stable, interpretable pattern that we can then try to falsify. This is a methodological demonstration, not a clinical interpretation. These percentiles are reference-relative and ancestry-sensitive. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

<DeckBox class="section-label">

Reliability
{.bare}

</DeckBox>

## Same Family, <DeckBox tag="span" class="green">18 Different CAD PRS</DeckBox>

<DeckBox class="content center">

![CAD PRS reliability heatmap](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/8205ecd955.png){.s32}
{.bare}

&#8203;<DeckBox tag="span" class="orange">Mother</DeckBox> in family top-2 across <DeckBox tag="span" class="green">17/18</DeckBox> PRS · <DeckBox tag="span" class="green">Manuel</DeckBox> in top-3 across <DeckBox tag="span" class="green">16/18</DeckBox> · <DeckBox tag="span" class="red">Sister</DeckBox> in top-3 across <DeckBox tag="span" class="green">17/18</DeckBox>
{.gap .small .s33}

18 CAD PRS from PGS Catalog spanning LDpred, LDpred2, PRS-CSx, PRSmix, AnnoPred, P+T, GWS-only · 64 to 6.6M variants · 2018 to 2026
{.small .muted .s31}

</DeckBox>

<DeckBox class="notes">

Reliability check. The previous slide showed Mother + both children at the top decile for CAD using one PRS. But which PRS did I pick? PGS000013, the Khera 2018 LDpred score. There are 84 CAD PRS in the PGS Catalog as of today. I scored my whole family against 18 of them, spanning the methodological landscape: LDpred, LDpred2, PRS-CSx, PRSmix, AnnoPred, P+T, GWS-only — from 64 variants to 6.6 million, and from 2018 to 2026. The headline: Mother is in the top 2 of the family across 17 of 18 scores. The relative within-family ordering is largely preserved across 18 CAD scores. This is Tier 2 cohort-grade validation: the conclusion does not depend on which PRS you pick. TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="section-label">

Tier 3 Setup
{.bare}

</DeckBox>

## The Benchmark: <DeckBox tag="span" class="green">Same Family, 2022</DeckBox>

<DeckBox class="two-col content s41">

<DeckBox class="s35">

![Corpas et al. 2022 BMC Medical Genomics cover](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/088fb2c9c4.png){.s34}
{.bare}

</DeckBox>

<DeckBox>

_Implementation of individualised polygenic risk score analysis: a test case of a family of four_
{.s36}

&#8203;<DeckBox tag="span" class="accent">Corpas</DeckBox>, <DeckBox tag="span" class="muted">Megy</DeckBox>, <DeckBox tag="span" class="muted">Metastasio</DeckBox>, <DeckBox tag="span" class="muted">Lehmann</DeckBox>
{.small .s37}

**BMC Medical Genomics** (2022) 15:207 · <DeckBox tag="span" class="accent">doi: 10.1186/s12920-022-01331-8</DeckBox>
{.small .muted .s38}

- &#8203;<DeckBox tag="span" class="green">Same four family members.</DeckBox> Same Sentieon VCFs.
- &#8203;<DeckBox tag="span" class="green">15 phenotypes</DeckBox>, \~37M SNPs, 1000 Genomes IBS/EUR reference.
- Manual pipeline: 95% SNP-overlap filter, no REF-aware imputation.
- Open access, CC-BY 4.0. Ground truth for slide 12.
  {.small .s39}

Four years later, the agent re-scores this cohort from scratch. Next slide: what matched, what shifted, and why.
{.small .muted .gap .s40}

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Before I show the agent-vs-paper comparison, I want to name the paper. This is Corpas, Megy, Metastasio, Lehmann. BMC Medical Genomics, 2022. Same four family members, same Sentieon VCFs, fifteen phenotypes, scored manually against a 1000 Genomes Iberian and European reference. Two things matter about this paper for the next slide. One: the methodology is deliberately different from what the agent does today. The 2022 pipeline used a 95% SNP-overlap filter, which discards informative positions. The agent uses REF-aware scoring via samtools faidx. Different missing-variant handling, different reference construction. Two: it is open access, CC-BY, and the tables are public. So the benchmark is verifiable. Anyone in this room can re-run it. That is the ground truth. Next slide is the comparison. TIMING: 0.75 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

<DeckBox class="section-label">

Validation Tier 3
{.bare}

</DeckBox>

## Agent vs <DeckBox tag="span" class="green">Peer-Reviewed Benchmark</DeckBox>

<DeckBox class="content">

Same 4 saliva WGS samples · same Sentieon VCFs (2021-02-18) · same PGS000013–17 weights · <DeckBox tag="span" class="accent">only missing-variant handling + reference differ</DeckBox>
{.center .small .s42}

| Score             | Member                   | 2022 paper {.center}   | Agent 2026 {.center}  | Δ {.center}           |
| ----------------- | ------------------------ | ---------------------- | --------------------- | --------------------- |
| **CAD**           | Father                   | 29.6 {.center}         | 52 {.center}          | +22 {.center .muted}  |
| Mother            | 96.6 {.center .elevated} | 99 {.center .elevated} | +2 {.center .muted}   |                       |
| Sister            | 89.9 {.center .elevated} | 97 {.center .elevated} | +7 {.center .muted}   |                       |
| Manuel            | 81.9 {.center .elevated} | 94 {.center .elevated} | +12 {.center .muted}  |                       |
| **IBD**           | Father                   | 43.5 {.center}         | 43 {.center .green}   | −0.5 {.center .green} |
| Mother            | 70.8 {.center}           | 70 {.center .green}    | −0.8 {.center .green} |                       |
| Sister            | 46.7 {.center}           | 47 {.center .green}    | +0.3 {.center .green} |                       |
| Manuel            | 46.7 {.center}           | 46 {.center .green}    | −0.7 {.center .green} |                       |
| {.prs-table .s43} |

&#8203;<DeckBox tag="span" class="highlight"><DeckBox tag="span" class="green">20/20</DeckBox> rank orderings preserved · IBD within <DeckBox tag="span" class="green">1 point</DeckBox> · CAD maternal-line top-decile replicates</DeckBox>
{.gap .small .center .s2}

Absolute percentile shifts are explainable from reference-distribution effects, not reversal of biological signal.
{.center .small .muted .s44}

</DeckBox>

<DeckBox class="notes">

SAY THIS: Same samples, same VCFs, same scoring weights. Only missing-variant handling and reference distribution differ. Despite those methodological differences, rank order is preserved across all 20 family-score comparisons. Absolute differences arise from reference distributions, not from reversal of biological signal. STOP THERE. --- The route to that 20 of 20 was not clean. The agent's first attempt at scoring produced CAD percentiles that were off by roughly threefold, because it treated missing-from-VCF positions as dosage zero rather than homozygous reference. Pre-fix, rank concordance with the 2022 benchmark was below 50%. Post-fix, 20 of 20 family-score comparisons preserve rank order. That bug was caught by comparing against the published benchmark. The fix, REF-aware scoring via samtools faidx, is what you see now. That failure is the reason I am arguing for tiered validation, not despite it. --- ONLY IF ASKED about the larger CAD shifts for Father and Manuel: the z-score shift is roughly 0.5 SD for everyone. Father sits where the CDF slope is steep, so the same shift moves more percentile points. IBD barely moves because its effect weights cancel the monomorphic-position contribution. That is the cleanest calibration diagnostic. TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

<DeckBox class="section-label">

Framework
{.bare}

</DeckBox>

## Tiered Validation for Agentic Genomics

<DeckBox class="content">

<DeckBox class="three-col s16">

<DeckBox class="card s6">

### Tier 1 Research-grade {.green}

Analytically derived ground truth.\
&#8203;<DeckBox tag="span" class="muted">e.g. KING kinship.</DeckBox>

</DeckBox>

<DeckBox class="card s18">

### Tier 2 Cohort-grade {.accent}

Population distributions + QC.\
&#8203;<DeckBox tag="span" class="muted">e.g. 1KG EUR percentiles.</DeckBox>

</DeckBox>

<DeckBox class="card s20">

### Tier 3 Clinical-grade (aspirational) {.purple}

Orthogonal gold standards.\
&#8203;<DeckBox tag="span" class="muted">e.g. NIST GIAB, CAP/CLIA.</DeckBox>

</DeckBox>

</DeckBox>

The contribution here is not the agent. It is a <DeckBox tag="span" class="accent">framework for evaluating agent-generated genomic results</DeckBox>.
{.gap .center .s45}

Corpas, Fatumo &amp; Guio. _Cell Genomics_ (in revision, 2026)
{.gap .center .small .muted .s30}

</DeckBox>

<DeckBox class="notes">

Tiered validation framework. Tier 1: analytically derived ground truth, like KING kinship which has a closed-form expectation of 0.25 for first-degree relatives. Tier 2: cohort-grade, comparing against population distributions like the 1000 Genomes EUR reference. Tier 3 is the level we would need for clinical-grade trust, using orthogonal standards like NIST Genome in a Bottle or CAP/CLIA proficiency panels. That tier is aspirational infrastructure, not current clinical equivalence. The contribution here is not the agent. It is a framework for evaluating agent-generated genomic results. Agentic genomics ships Tier 1 for free and makes Tier 2 routine. Tier 3 is what we should be building towards. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="section-label">

Recap
{.bare}

</DeckBox>

## For Many Analyses, the Bottleneck Is <DeckBox tag="span" class="accent">Moving</DeckBox>

<DeckBox class="two-col content">

<DeckBox>

### Yesterday: Pipeline construction {.orange .s46}

- Conda hell
- Format wrangling
- Dependency conflicts
- Two weeks of plumbing for one analysis

</DeckBox>

<DeckBox>

### Today: Validation {.green .s46}

- &#8203;<DeckBox tag="span" class="accent">Reproducibility</DeckBox>: is every run logged and rerunnable?
- &#8203;<DeckBox tag="span" class="accent">Clinical safety</DeckBox>: can we trust the answer?
- &#8203;<DeckBox tag="span" class="accent">Equity</DeckBox>: does it transfer across populations?
- &#8203;<DeckBox tag="span" class="accent">Domain expertise</DeckBox>: what must a human still verify?

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="highlight s47">Agents do not remove the need for domain expertise. They change <DeckBox tag="span" class="accent">where</DeckBox> it is applied.</DeckBox>
{.gap .center}

&#8203;<DeckBox tag="span" class="muted">This is a single controlled case. The open question is how broadly this holds.</DeckBox>
{.gap .small .center .s2}

<DeckBox class="content s2">

Current failure modes that require human intervention <DeckBox tag="span" class="red">(not edge cases; routine in real-world data)</DeckBox>:
{.small .center .muted .s48}

<DeckBox class="four-col s50">

<DeckBox class="s49">

&#8203;<DeckBox tag="span" class="red">Ambiguous metadata</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s49">

&#8203;<DeckBox tag="span" class="red">Ancestry mismatch</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s49">

&#8203;<DeckBox tag="span" class="red">Low-quality VCFs</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s49">

&#8203;<DeckBox tag="span" class="red">Incompatible builds</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

Corpas, Fatumo &amp; Guio. _Cell Genomics_ (in revision, 2026)
{.center .small .muted .s8}

<DeckBox class="notes">

For a growing class of routine genomic analyses, particularly those involving standardised pipelines on well-characterised data, orchestration is becoming cheaper. That makes validation, calibration, and provenance more important. Agents do not remove the need for domain expertise. They change where domain expertise is applied. The validation challenge has four dimensions: reproducibility, clinical safety, equity across populations, and the role of domain expertise. Each dimension needs infrastructure that does not yet exist at scale. That is increasingly where this department and the broader stat gen community come in. This is a single controlled case. The open question is how broadly this holds. I should also be explicit about where this currently breaks. Ambiguous metadata, ancestry mismatch between sample and reference, low-quality VCFs, and incompatible genome builds are all current failure modes. These are not edge cases. These are routine in real-world data. They require human intervention. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="14" class="title-slide">

## Where I'd Love <DeckBox tag="span" class="green">SCGG's Help</DeckBox>

<DeckBox class="content s21">

<DeckBox class="three-col">

<DeckBox class="card s51">

<DeckBox class="emoji">

👪
{.bare}

</DeckBox>

### Primary: TwinsUK validation {.green}

Test whether this framework is genuinely useful on a cohort KCL trusts.

</DeckBox>

<DeckBox class="card s52">

<DeckBox class="emoji">

🧬
{.bare}

</DeckBox>

### Wrap a method as a skill {.accent}

If any SCGG method owners want to wrap a method, I would welcome that.

</DeckBox>

<DeckBox class="card s52">

<DeckBox class="emoji">

🏆
{.bare}

</DeckBox>

### Co-build a benchmark {.purple}

If there is appetite, we can discuss a benchmark effort.

</DeckBox>

</DeckBox>

Any collaboration has to be <DeckBox tag="span" class="green">scientifically fair and visibly reciprocal</DeckBox>.
{.gap .small .center .s21}

</DeckBox>

<DeckBox class="gap s55">

<DeckBox class="s54">

![GitHub](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/057d616bae.png){.s53} <DeckBox tag="span" class="small accent">github\.com/ClawBio/ClawBio</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s54">

![Docs](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/54974eaf96.png){.s53} <DeckBox tag="span" class="small accent">docs.clawbio\.ai</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s54">

![LinkedIn](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/3d2a812be6.png){.s53} <DeckBox tag="span" class="small accent">linkedin.com/in/manuelcorpas</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

Test it on data you trust.
{.gap .green .s56}

TwinsUK would be an obvious place to start. Thank you.
{.small .muted .s57}

<DeckBox class="notes">

Test it on data you trust. \[PAUSE\] TwinsUK would be an obvious place to start. The cards on screen show the other options if people are interested, but the core invitation is that simple. Any collaboration has to be scientifically fair and visibly reciprocal. Thank you. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="15">

<DeckBox class="section-label">

Supplementary
{.bare}

</DeckBox>

## Learn More

<DeckBox class="two-col content">

<DeckBox>

![docs.clawbio.ai](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/416549dbec.png){.s58}
{.bare}

</DeckBox>

<DeckBox class="s61">

### docs.clawbio\.ai {.accent .s35}

- Tutorials — build your first skill in 10 min
- Skill reference for all 48 skills
- Past presentations &amp; talks
- Contributing guide &amp; SKILL.md spec
- Hackathon materials
  {.s59}

![docs.clawbio.ai QR](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/94cfecb97b.png){.s60}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Supplementary slide. Everything you need to get started is at docs.clawbio\.ai. Tutorials walk you through building your first skill in 10 minutes. The skill reference covers all 48 skills. Past presentations and talks are archived. The contributing guide and SKILL.md specification explain how to ship your own skill.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="16">

<DeckBox class="section-label">

Supplementary
{.bare}

</DeckBox>

## Next Hackathon: <DeckBox tag="span" class="green">23 April</DeckBox>, London

<DeckBox class="two-col content">

<DeckBox class="s61">

### AI Agents for Health ClawBio Hackathon {.green .s35}

- &#8203;<DeckBox tag="span" class="accent">Thursday 23 April 2026</DeckBox>
- University of Westminster, 115 New Cavendish St
- Build new ClawBio skills, extend existing ones
- Genomics, pharmacogenomics, digital health
- Beginners welcome — ClawBio &amp; CS students
  {.s59}

![Hackathon Luma QR](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/2de8916332.png){.s60}
{.bare}

luma.com/8qtu0xaz
{.small .accent}

</DeckBox>

<DeckBox>

![ClawBio Hackathon](/docs/presentations/kcl-scgg-agentic-genomics-2026/media/6802add7f8.png){.s62}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Supplementary slide. The next ClawBio hackathon is in 8 days, on Thursday 23 April, at the University of Westminster on New Cavendish Street. Build new skills, extend existing ones, work in teams. Topics range from genomics to pharmacogenomics to digital health. Beginners are explicitly welcome. Scan the QR or visit luma.com/8qtu0xaz.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="17">

<DeckBox class="section-label">

Q&amp;A Backup
{.bare}

</DeckBox>

## Q: So what do you tell Mother? {.s63}

<DeckBox class="content">

- 99th percentile CAD PRS → <DeckBox tag="span" class="val">\~3x baseline lifetime risk</DeckBox> (Khera 2018 odds ratios)
- This is a <DeckBox tag="span" class="accent">risk modifier</DeckBox>, not a diagnosis
- Appropriate action: enhanced cardiovascular screening, lipid panel, discussion with GP, standard primary prevention assessment
- &#8203;<DeckBox tag="span" class="red">NOT appropriate</DeckBox>: statin prescription or lifestyle change based on PRS alone
- PRS integrates with family history, blood pressure, lipids, smoking, lifestyle — it's one variable in a multivariable risk model
- Requires <DeckBox tag="span" class="accent">Tier 3 clinical-grade validation</DeckBox> before any individual-level clinical action — this is exactly the boundary the agent must not cross

</DeckBox>

</DeckSlide>

</SlideDeck>
