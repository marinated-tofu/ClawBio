---
title: 'The Future of Biology Is Agentic | Manuel Corpas (UK DRI Imperial)'
description: 'Slides: The Future of Biology Is Agentic | Manuel Corpas (UK DRI Imperial).'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/imperial-future-of-biology-2026.css'
</script>

<SlideDeck :total="15" class="cb-deck--imperial-future-of-biology-2026">

<DeckSlide :n="0" class="title-slide">

# The Future of Biology Is <DeckBox tag="span" class="green">Agentic</DeckBox>

<DeckBox class="subtitle">

From orchestration to validation: agent-native skill libraries as the path to clinical-grade genomic AI
{.bare}

</DeckBox>

<DeckBox class="author">

Manuel Corpas
{.bare}

</DeckBox>

<DeckBox class="meta">

Senior Lecturer in Genomics, AI, and Data Science\
University of Westminster\
UK DRI seminar · Imperial College London · 29 April 2026
{.bare}

</DeckBox>

<DeckBox class="notes">

Two papers underpin this talk. First, a Perspective in revision at Cell Genomics with Segun Fatumo and Heinner Guio defining what agentic genomics is, what it is not, and the validation framework we propose. Second, an empirical benchmark with Alfredo Iacoangeli, Fatumo, and Guio, in submission to Briefings in Bioinformatics, that tests whether the framework actually delivers on clinical-grade pharmacogenomics. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="section-label">

The shift
{.bare}

</DeckBox>

## Two Waves of LLMs in Biology

![FIRST WAVE Information retrieval · chat · summarisation tool use, code execution SECOND WAVE Autonomous execution · multi-step planning Bottleneck: code production → validation & judgement researcher: producer → evaluator](/docs/presentations/imperial-future-of-biology-2026/media/0c47fb511b.svg){.s1}

<DeckBox class="two-col content">

<DeckBox>

### First wave: information retrieval {.s2}

- Summarising papers, answering pathway questions, extracting structured data from text.
- &#8203;<DeckBox tag="span" class="muted">Useful but incremental.</DeckBox>

</DeckBox>

<DeckBox>

### Second wave: autonomous execution {.s3}

- Modern LLMs can <DeckBox tag="span" class="green">write, debug, and execute code</DeckBox>.
- Connected to file systems, databases, command-line tools, they plan multi-step operations and adapt on intermediate results.
- The researcher's role shifts from <DeckBox tag="span" class="highlight">producing analyses to evaluating them</DeckBox>.

</DeckBox>

</DeckBox>

Corpas, Fatumo, Guio. Agentic Genomics: From Pipeline Automation to Autonomous Validation. _Cell Genomics_ (in revision), 2026.
{.small .gap .s4}

<DeckBox class="notes">

The point I want to plant: this is not a chatbot story. The interesting thing is autonomous tool use with consequence. Once the model is acting, the rate-limiting step shifts. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="section-label">

Definition
{.bare}

</DeckBox>

## Defining <DeckBox tag="span" class="green">Agentic Genomics</DeckBox>

![AGENTIC GENOMICS 1. Autonomy Decisions during execution, not a static workflow. 2. Domain constraint Structured library of validated skills, not ad hoc code. 3. Iterative refinement Evaluates intermediate results, recovers from errors. 4. Natural-language mediation Researcher describes intent; agent translates to execution.](/docs/presentations/imperial-future-of-biology-2026/media/2f482cbdf6.svg){.s5}

Jointly necessary. <DeckBox tag="span" class="green">Falsifiable</DeckBox> via the _perturbation test_: an agent that ignores perturbed intermediate outputs is not agentic.
{.small .s6}

<DeckBox class="notes">

Full definition (delivered verbally): "The use of autonomous AI agents, powered by large language models and operating within domain-constrained skill libraries, to discover, plan, execute, and iteratively refine multi-step genomic analyses, where the agent exercises runtime decision-making over tool selection, parameterisation, error handling, and output evaluation." These four conditions are deliberately strict. They exclude workflow automation (Nextflow, Snakemake, Galaxy, no runtime decisions). They exclude AutoML (search within a fixed space). They exclude LLM-assisted scripting (you execute, not the agent). And they exclude general-purpose biomedical copilots (information retrieval, no multi-step execution against real data). TIMING: 2 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

<DeckBox class="section-label">

Figure 1 · Cell Genomics (in revision)
{.bare}

</DeckBox>

## The Paradigm Shift: <DeckBox tag="span" class="accent">Code Production</DeckBox> to <DeckBox tag="span" class="green">Validation</DeckBox>

![Figure 1: Traditional vs Agentic Workflow](/docs/presentations/imperial-future-of-biology-2026/media/56030b07f0.png){.fig-img}
{.bare}

**(A)** Traditional workflow. Researcher writes code, configures tools, runs pipelines, interprets results. The bottleneck is code production. **(B)** Agentic workflow. Researcher describes intent in natural language; an AI agent discovers and executes skills from a modular library; researcher validates results. The bottleneck shifts to <DeckBox tag="span" class="green">validation and judgement</DeckBox>.
{.fig-caption}

<DeckBox class="notes">

This is the central diagram of the Cell Genomics Perspective (in revision). The skills shown in panel B are real ClawBio skills: pharmacogenomics, variant annotation, ancestry estimation, drug safety, genome QC, PRS calculation, nutri-genomics, structural variants. Same audience question for the rest of the talk: what does it take to make panel B trustworthy? TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="section-label">

The new bottleneck
{.bare}

</DeckBox>

## The Validation Bottleneck: <DeckBox tag="span" class="red">Silent, Plausible-Looking Failure</DeckBox>

AI agents produce results <DeckBox tag="span" class="red">faster than humans can verify them</DeckBox>.
{.s7}

<DeckBox class="s12">

<DeckBox class="card s10">

<DeckBox class="s8">

AUTOBA
{.bare}

</DeckBox>

Pipelines omitted critical steps; wrong tool selected for the data type.
{.s2}

Zhou et al., _Adv. Sci._ 2024.
{.s9}

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s8">

SINGLE-CELL AGENTS
{.bare}

</DeckBox>

Incomplete experimental designs; inconsistent recommendations for identical queries.
{.s2}

Zhou et al., _Brief. Bioinform._ 2025.
{.s9}

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s8">

BOIKO ET AL. · NATURE 2023
{.bare}

</DeckBox>

Syntactically correct, scientifically invalid protocols passing basic execution checks.
{.s2}

Boiko et al., _Nature_ 624, 570–578 (2023).
{.s9}

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s8">

CLAWBIO EARLY AUDIT
{.bare}

</DeckBox>

A skill silently returned <DeckBox tag="span" class="red">"all normal" for 51 drugs</DeckBox> on an empty input file.
{.s2}

Independent audit (S. Kornilov, `clawbio_bench`{.s11}); ClawBio v0.5.0, Zenodo 2026.
{.s9}

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="highlight">Silent degradation to plausible-looking but incorrect results.</DeckBox>
{.s13}

<DeckBox class="notes">

Each of these is from an independently developed system. The convergence is the point: this is structural, not a one-off bug. The 51-drug ClawBio incident is mine, surfaced by a community auditor. We discovered it because the platform is open. That's an argument for transparency. TIMING: 2 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="section-label">

Framework
{.bare}

</DeckBox>

## A Tiered Validation Framework

<DeckBox class="content">

![Research-grade Hypothesis exploration Unit tests, all outputs reviewed Benchmarked Publishable analyses Public references (GIAB), published metrics Clinical-grade Patient care, diagnostic reporting External multi-site, signed bundles, CLIA/CAP Validation rigour, consequence of error →](/docs/presentations/imperial-future-of-biology-2026/media/ce6b231220.svg){.s14}

<DeckBox class="three-col s20">

<DeckBox class="card s17">

### Research-grade {.green .s15}

- Hypothesis exploration
- Unit tests, adversarial inputs
- All outputs reviewed
- False positives tolerable
  {.s16}

</DeckBox>

<DeckBox class="card s18">

### Benchmarked {.accent .s15}

- Publishable analyses
- Public references (GIAB, scRNA-seq)
- Independent benchmarking
- Published metrics &amp; failure modes
  {.s16}

</DeckBox>

<DeckBox class="card s19">

### Clinical-grade {.purple .s15}

- Patient care, diagnostic reporting
- External multi-site validation
- FDA/EMA alignment
- Signed reproducibility bundles
- CLIA/CAP compliance
  {.s16}

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="accent">Validation proportional to consequence.</DeckBox> Agent platforms must enforce tier boundaries and expose <DeckBox tag="span" class="green">deterministic replay</DeckBox>: a logged sequence of decisions must be exactly reproducible.
{.gap .center .s21}

Corpas, Fatumo &amp; Guio. _Cell Genomics_ (in revision), 2026 · Table 2.
{.gap .center .small .muted .s22}

</DeckBox>

<DeckBox class="notes">

This is the structural response to silent failure. The tiers are not prescriptive labels; they are calibrated to risk. A skill at research-grade can be invoked freely for hypothesis generation. The same skill cannot be invoked for clinical use without external multi-site validation, signed bundles, and deterministic replay. The next slides ask whether any currently shippable skill can satisfy clinical-grade. TIMING: 2 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="section-label">

The skill library under test
{.bare}

</DeckBox>

## Claw<DeckBox tag="span" class="green">Bio</DeckBox> {.s23}

An agent-native skill library for bioinformatics.
{.s24}

Open-source · local-first · reproducible
{.s25}

<DeckBox class="s32">

<DeckBox class="s28">

<DeckBox class="s26">

58
{.bare}

</DeckBox>

<DeckBox class="s27">

skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s29">

767
{.bare}

</DeckBox>

<DeckBox class="s27">

GitHub stars
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s30">

20+
{.bare}

</DeckBox>

<DeckBox class="s27">

contributors
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s31">

MIT
{.bare}

</DeckBox>

<DeckBox class="s27">

license
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s36">

&#8203;<DeckBox tag="span" class="s34">`pharmgx-reporter`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`variant-annotation`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`claw-ancestry-pca`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`gwas-prs`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`scrna-orchestrator`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`mendelian-randomisation`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`wes-clinical-report-en`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`methylation-clock`{.s33}</DeckBox> <DeckBox tag="span" class="s35">+ 50 more</DeckBox>
{.bare}

</DeckBox>

`github.com/ClawBio/ClawBio`{.s33} · <DeckBox tag="span" class="s37">the artifact under test in the empirical benchmark that follows.</DeckBox>
{.s38}

<DeckBox class="notes">

Hero slide. Establish ClawBio as a real, public, open-source artifact before the benchmark. The 58 skills span pharmacogenomics, variant annotation, ancestry/PCA, GWAS/PRS, single-cell, multi-omics, MR, clinical reporting (EN + ES). The benchmark in the next slides tests ONE skill: pharmgx-reporter. The framework slide above (tiered validation) is what ClawBio implements; this slide is the bridge between abstract framework and concrete empirical test. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

<DeckBox class="section-label">

Empirical question
{.bare}

</DeckBox>

## Can a Plain-Text `SKILL.md` Reach Clinical-Grade?

- Domain: <DeckBox tag="span" class="accent">pharmacogenomics</DeckBox>. Genotype to phenotype to drug recommendation, ground truth from CPIC guidelines.
- Stakes: real. <DeckBox tag="span" class="red">DPYD rs3918290 T/T</DeckBox> + standard fluorouracil = potentially lethal.
- If specification cannot improve reliability here, where the guideline is fixed and the consequences are clinically measurable, it is unlikely to help in less structured domains.
  {.s39}

An empirical test: <DeckBox tag="span" class="green">does specification close the gap?</DeckBox>
{.gap .s40}

<DeckBox class="notes">

Frame the question crisply: pharmacogenomics is the right test bed because the guideline is fixed (CPIC) and the stakes are clinically measurable. If specification does not help here, it does not help anywhere. Next slide: the experimental design. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="section-label">

Experimental design
{.bare}

</DeckBox>

## &#8203;<DeckBox tag="span" class="green">1,728</DeckBox> Evaluations: A Factorial Benchmark

![8 frontier LLMs 4 vendors × 12 PGx test cases 8 genes × 3 populations EUR / AMR / AFR × 2 conditions with / without spec × 3 independent runs stochastic test = 1,728 total evaluations FACTORIAL DESIGN A ClawBio skill specification is the experimental treatment; the factor varied in the second condition.](/docs/presentations/imperial-future-of-biology-2026/media/5619af589b.svg){.s41}

**Skill under test:**{.s42} `pharmgx-reporter`{.s43} · <DeckBox tag="span" class="s37">ClawBio v0.5.0 · genotype → phenotype → drug recommendation</DeckBox>
{.s44}

**Models:**{.s42} Claude Opus 4, Sonnet 4 · GPT-5.2, GPT-4.1, o3, o4-mini · Gemini 2.5 Flash · DeepSeek V3.
{.s45}

<DeckBox class="notes">

Population contexts: European (Corpasome family WGS), admixed Latin American (Peruvian Genome Project, 109 WGS, 7 sub-populations), East African (Uganda Genome Resource, 6,407 WGS). Curated by Heinner Guio and Segun Fatumo respectively. The factorial design lets us isolate each factor: model, gene/test-case, population, treatment, run-to-run stochasticity. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

<DeckBox class="section-label">

Result 1 · without specification
{.bare}

</DeckBox>

## Frontier LLMs Alone Are <DeckBox tag="span" class="red">Not Clinical-Grade</DeckBox>

<DeckBox class="stat-grid">

<DeckBox class="stat">

<DeckBox class="num s46">

92\.4%
{.bare}

</DeckBox>

<DeckBox class="label">

Mean phenotype\
accuracy (A1)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s47">

61%
{.bare}

</DeckBox>

<DeckBox class="label">

Worst model\
(Gemini 2.5 Flash)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s47">

7
{.bare}

</DeckBox>

<DeckBox class="label">

DPYD lethal-case\
errors (of 67 parsed)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s47">

87\.5%
{.bare}

</DeckBox>

<DeckBox class="label">

Perfect 3-run\
consistency
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

- Same model, same input, different runs: <DeckBox tag="span" class="red">stochastic drift across reruns</DeckBox>.
- "92% accuracy" sounds fine. <DeckBox tag="span" class="highlight">For the DPYD homozygote, 92% means roughly 1 in 12 patients receives a potentially lethal recommendation.</DeckBox>
- Failure modes: confabulated population data, format non-compliance, miscalled metaboliser status.
  {.s48}

Average accuracy hides the tail. <DeckBox tag="span" class="red">The tail is what hurts patients.</DeckBox>
{.gap .s13}

<DeckBox class="notes">

Average accuracy hides the tail. The tail is what gets people hurt. The consistency rate (87.6 percent) is computed as the fraction of model x test-case x population combinations where all parsed runs agreed and were correct, with at least 2 of 3 runs producing parseable output. Next slide shows the per-model bars. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="section-label">

Result 1 · per-model view
{.bare}

</DeckBox>

## Specification Closes the Gap on <DeckBox tag="span" class="green">Every Tier-A Axis</DeckBox>

![Figure 2: Tier A clinical correctness, with vs without ClawBio specification](/docs/presentations/imperial-future-of-biology-2026/media/1445656d89.png){.fig-img .s49}
{.bare}

Three Tier A axes across 8 models: phenotype accuracy, drug recommendation, clinical safety. <DeckBox tag="span" class="muted">Grey = without specification</DeckBox> — wide spread, long error bars (Gemini 2.5 Flash, o3 on drug recommendation). <DeckBox tag="span" class="green">Green = with ClawBio specification</DeckBox> — previewed here; the consistency mechanism is the next slide.
{.fig-caption}

<DeckBox class="notes">

The figure makes the variance visible: it is not just that some models are worse on average; the spread within each model on each axis is large. The error bars are 95% CIs across 3 runs × 3 populations × 12 cases = 36 trials per model per condition. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

<DeckBox class="section-label">

Result 2 · with ClawBio specification
{.bare}

</DeckBox>

## Specification Eliminates <DeckBox tag="span" class="green">Stochastic Variation</DeckBox>

![WITHOUT SPECIFICATION 87.5% perfect 3-run consistency 239 / 273 evaluable cells SKILL.md WITH SPECIFICATION 100% across all 8 models 288 / 288 evaluable cells SAME MODEL · SAME INPUT · SAME OUTPUT Evaluable = (model, test case, population) cells with ≥2 of 3 parseable runs.](/docs/presentations/imperial-future-of-biology-2026/media/3762e1f379.svg){.s50}

Same model, same input, same output, across <DeckBox tag="span" class="green">every Tier-A axis and every population</DeckBox>.
{.s51}

<DeckBox class="notes">

The headline number: stochastic drift drops from 12.5% (34 of 273 cells) to 0% (288 of 288 cells). Three failure modes eliminated in one intervention: stochastic variation, format non-compliance, miscalls. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

<DeckBox class="section-label">

Result 2 · per-cell view
{.bare}

</DeckBox>

## Per-Model × Per-Test-Case <DeckBox tag="span" class="green">Consistency Heatmap</DeckBox>

**How to read:** rows = 8 models · columns = 12 PGx test cases · cell colour = % of 3 runs that returned the correct phenotype (green = 100%, red = 0%).
{.s52}

![Figure: Consistency heatmap, no_spec vs with_spec](/docs/presentations/imperial-future-of-biology-2026/media/44d09ee7ff.png){.fig-img .s53}
{.bare}

**Left** without spec: scattered red cells — same model, same input, different runs disagree. **Right** with ClawBio specification: <DeckBox tag="span" class="green">the red disappears entirely</DeckBox>. Every cell across 8 models × 12 test cases × 3 populations returns the correct phenotype on every run.
{.fig-caption}

<DeckBox class="notes">

Red cells on the left are stochastic (same model, same input, different runs disagree). With spec they vanish entirely across all 8 models. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="section-label">

Result 3 · equity
{.bare}

</DeckBox>

## The Population Gap: <DeckBox tag="span" class="red">6 of 7 Lethal Errors</DeckBox> Were Non-European

DPYD homozygote · standard fluorouracil · without specification
{.s54}

![EUROPEAN Corpasome family WGS 1 lethal-case error / 23 LATIN AMERICAN Peruvian Genome Project (109 WGS) 3 lethal-case errors / 20 EAST AFRICAN Uganda Genome Resource (6,407 WGS) 3 lethal-case errors / 24 6/7 non-European lethal errors DPYD HOMOZYGOTE LETHAL-CASE ERRORS BY POPULATION no_spec, all 8 models, 3 runs each](/docs/presentations/imperial-future-of-biology-2026/media/f47d0f7ca7.svg){.s55}

Models default to European-dominant training data. <DeckBox tag="span" class="green">With specification, every error vanishes.</DeckBox>
{.s56}

Errors counted as A1=0 on dpyd\_hom (parsed runs only). Lethality per CPIC DPYD Guideline (Henricks et al., _Clin Pharmacol Ther_ 2020; doi:10.1002/cpt.1830).
{.small .muted .s57}

<DeckBox class="notes">

Why this is structural: models default to European resources because that is what is statistically abundant in their training data. The ClawBio specification carries curated population-specific data from Fatumo (East African) and Guio (Latin American) that the model would otherwise confabulate. The next slide shows the per-population accuracy curves. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="14">

<DeckBox class="section-label">

Closing thesis
{.bare}

</DeckBox>

## Five Principles for <DeckBox tag="span" class="green">Responsible Agentic Genomics</DeckBox>

<DeckBox class="s61">

<DeckBox class="s60">

<DeckBox class="s58">

01
{.bare}

</DeckBox>

<DeckBox class="s59">

Domain expertise is irreducible
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

02
{.bare}

</DeckBox>

<DeckBox class="s59">

Validation proportional to consequence
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

03
{.bare}

</DeckBox>

<DeckBox class="s59">

Transparency is non-negotiable
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

04
{.bare}

</DeckBox>

<DeckBox class="s59">

Skills testable by design
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

05
{.bare}

</DeckBox>

<DeckBox class="s59">

Equity must be engineered
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s64">

<DeckBox class="s62">

THE CENTRAL THESIS
{.bare}

</DeckBox>

Agentic genomics shifts the bottleneck from <DeckBox tag="span" class="muted">pipeline construction</DeckBox> to <DeckBox tag="span" class="green">validation</DeckBox>. A plain-text skill specification can satisfy two of three clinical-grade requirements; <DeckBox tag="span" class="green">external multi-site validation is the open work</DeckBox>.
{.s63}

</DeckBox>

Corpas, Fatumo, Guio. _Cell Genomics_ (in revision), 2026 · Corpas, Iacoangeli, Fatumo, Guio. _Briefings in Bioinformatics_, in submission 2026.
{.small .muted .s65}

<DeckBox class="notes">

Close on the central thesis, not on a pitch. Read the principles, then the closing line. The question is no longer whether agentic genomics will be adopted; it is whether the field will establish the standards required to make it trustworthy before it becomes ubiquitous. TIMING: 2 min, leaving 5 to 7 min Q&amp;A within the 30-min recorded slot.
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
