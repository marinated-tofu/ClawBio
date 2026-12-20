---
title: 'The Future of Genomics in an Agentic World | Manuel Corpas (KCL Hackathon)'
description: 'Slides: The Future of Genomics in an Agentic World | Manuel Corpas (KCL Hackathon).'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/kcl-hackathon-agentic-genomics-2026.css'
</script>

<SlideDeck :total="14" class="cb-deck--kcl-hackathon-agentic-genomics-2026">

<DeckSlide :n="0" class="title-slide">

# The Future of Genomics in an <DeckBox tag="span" class="green">Agentic</DeckBox> World

<DeckBox class="subtitle">

Agentic AI can run any genomic analysis. The hard part is trusting it.
{.bare}

</DeckBox>

<DeckBox class="author">

Manuel Corpas
{.bare}

</DeckBox>

<DeckBox class="meta">

Senior Lecturer in Genomics, AI, and Data Science\
University of Westminster\
Hackathon · King's College London · 18 June 2026
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="section-label">

The shift
{.bare}

</DeckBox>

## Two Waves of LLMs in Biology

![FIRST WAVE Information retrieval · chat · summarisation tool use, code execution SECOND WAVE Autonomous execution · multi-step planning Bottleneck: code production → validation & judgement researcher: producer → evaluator](/docs/presentations/kcl-hackathon-agentic-genomics-2026/media/0c47fb511b.svg){.s1}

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

![AGENTIC GENOMICS 1. Autonomy Decisions during execution, not a static workflow. 2. Domain constraint Structured library of validated skills, not ad hoc code. 3. Iterative refinement Evaluates intermediate results, recovers from errors. 4. Natural-language mediation Researcher describes intent; agent translates to execution.](/docs/presentations/kcl-hackathon-agentic-genomics-2026/media/2f482cbdf6.svg){.s5}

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

![Figure 1: Traditional vs Agentic Workflow](/docs/presentations/kcl-hackathon-agentic-genomics-2026/media/56030b07f0.png){.fig-img}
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

The skill library under test
{.bare}

</DeckBox>

## Claw<DeckBox tag="span" class="green">Bio</DeckBox> {.s14}

An agent-native skill library for bioinformatics.
{.s15}

Open-source · local-first · reproducible
{.s16}

<DeckBox class="s23">

<DeckBox class="s19">

<DeckBox class="s17">

87
{.bare}

</DeckBox>

<DeckBox class="s18">

skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s19">

<DeckBox class="s20">

973
{.bare}

</DeckBox>

<DeckBox class="s18">

GitHub stars
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s19">

<DeckBox class="s21">

44
{.bare}

</DeckBox>

<DeckBox class="s18">

contributors
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s19">

<DeckBox class="s22">

MIT
{.bare}

</DeckBox>

<DeckBox class="s18">

license
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s27">

&#8203;<DeckBox tag="span" class="s25">`pharmgx-reporter`{.s24}</DeckBox> <DeckBox tag="span" class="s25">`variant-annotation`{.s24}</DeckBox> <DeckBox tag="span" class="s25">`claw-ancestry-pca`{.s24}</DeckBox> <DeckBox tag="span" class="s25">`gwas-prs`{.s24}</DeckBox> <DeckBox tag="span" class="s25">`scrna-orchestrator`{.s24}</DeckBox> <DeckBox tag="span" class="s25">`mendelian-randomisation`{.s24}</DeckBox> <DeckBox tag="span" class="s25">`wes-clinical-report-en`{.s24}</DeckBox> <DeckBox tag="span" class="s25">`methylation-clock`{.s24}</DeckBox> <DeckBox tag="span" class="s26">+ 79 more</DeckBox>
{.bare}

</DeckBox>

`github.com/ClawBio/ClawBio`{.s24} · <DeckBox tag="span" class="s28">the artifact under test in the empirical benchmark that follows.</DeckBox>
{.s29}

<DeckBox class="notes">

Hero slide. Establish ClawBio as a real, public, open-source artifact before the benchmark. The 87 skills span pharmacogenomics, variant annotation, ancestry/PCA, GWAS/PRS, single-cell, multi-omics, MR, clinical reporting (EN + ES). The benchmark in the next slides tests ONE skill: pharmgx-reporter. The framework slide above (tiered validation) is what ClawBio implements; this slide is the bridge between abstract framework and concrete empirical test. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="section-label">

Empirical question
{.bare}

</DeckBox>

## Can a Plain-Text `SKILL.md` Reach Clinical-Grade?

- Domain: <DeckBox tag="span" class="accent">pharmacogenomics</DeckBox>. Genotype to phenotype to drug recommendation, ground truth from CPIC guidelines.
- Stakes: real. <DeckBox tag="span" class="red">DPYD rs3918290 T/T</DeckBox> + standard fluorouracil = potentially lethal.
- If specification cannot improve reliability here, where the guideline is fixed and the consequences are clinically measurable, it is unlikely to help in less structured domains.
  {.s30}

An empirical test: <DeckBox tag="span" class="green">does specification close the gap?</DeckBox>
{.gap .s31}

<DeckBox class="notes">

Frame the question crisply: pharmacogenomics is the right test bed because the guideline is fixed (CPIC) and the stakes are clinically measurable. If specification does not help here, it does not help anywhere. Next slide: the experimental design. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

<DeckBox class="section-label">

Experimental design
{.bare}

</DeckBox>

## The first large-scale test of <DeckBox tag="span" class="green">where trust must live</DeckBox>

<DeckBox class="s37">

<DeckBox class="s19">

<DeckBox class="s32">

110
{.bare}

</DeckBox>

<DeckBox class="s33">

CPIC cases
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s34">

×
{.bare}

</DeckBox>

<DeckBox class="s19">

<DeckBox class="s32">

9
{.bare}

</DeckBox>

<DeckBox class="s33">

frontier LLMs
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s34">

×
{.bare}

</DeckBox>

<DeckBox class="s19">

<DeckBox class="s32">

3
{.bare}

</DeckBox>

<DeckBox class="s33">

ancestries
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s34">

×
{.bare}

</DeckBox>

<DeckBox class="s19">

<DeckBox class="s32">

3
{.bare}

</DeckBox>

<DeckBox class="s33">

replicates
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s34">

\=
{.bare}

</DeckBox>

<DeckBox class="s36">

<DeckBox class="s35">

44,550
{.bare}

</DeckBox>

<DeckBox class="s33">

scored evaluations
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s44">

<DeckBox class="s40">

<DeckBox class="s38">

The model reasons
{.bare}

</DeckBox>

<DeckBox class="s39">

stochastic · unauditable
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s41">

→
{.bare}

</DeckBox>

<DeckBox class="s43">

<DeckBox class="s42">

The skill executes
{.bare}

</DeckBox>

<DeckBox class="s39">

deterministic · auditable
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

One question across every condition: <DeckBox tag="span" class="green">where does correctness have to live?</DeckBox>
{.gap .center .s45}

<DeckBox class="fig-caption">

&#8203;<DeckBox tag="span" class="muted">Corpas, Iacoangeli, Bourdenx, Aldraimli, Skene, Fatumo, Guio. bioRxiv 2026.</DeckBox>
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="section-label">

Result
{.bare}

</DeckBox>

## Trust is <DeckBox tag="span" class="green">architectural</DeckBox>, not a property of the model

![Phenotype accuracy by condition (80.6, 89.5, 95.5, 93.3, 100 percent) and a clinical-grade guarantees matrix where only skill-execution and the answer-supplied control satisfy all five guarantees: comparable accuracy, deterministic mapping, auditability, model-invariance and population-invariance](/docs/presentations/kcl-hackathon-agentic-genomics-2026/figures/result-workflow.svg){.s46}
{.bare}

<DeckBox class="fig-caption">

Accuracy climbs as correctness is constrained (free-prompt 80.6% → skill-reasoning 95.5% → control 100%), but <DeckBox tag="span" class="green">only executing the skill delivers all four clinical-grade guarantees</DeckBox>: deterministic, auditable, model-invariant, population-invariant. The model is not the system; the architecture is.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

<DeckBox class="section-label">

The counterintuitive result
{.bare}

</DeckBox>

## Giving the model the right guideline made it <DeckBox tag="span" class="red">more dangerous</DeckBox>

![Lethal-class safety error rate by condition: free-prompt 24.6%, RAG 36.6% (worst), skill-reasoning 8.5%, skill-execution 15.3%, control 0%. Retrieval-augmenting raised lethal errors by 12 points](/docs/presentations/kcl-hackathon-agentic-genomics-2026/figures/paradox-workflow.svg){.s46}
{.bare}

<DeckBox class="fig-caption">

Retrieval-augmenting the model with the correct CPIC text <DeckBox tag="span" class="red">raised lethal-class errors from 24.6% to 36.6%</DeckBox> while raising surface accuracy. Only executing the validated skill as code drives lethal errors toward zero. <DeckBox tag="span" class="highlight">Correctness must be executed, not reasoned or retrieved.</DeckBox>
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="section-label">

And it is not equal
{.bare}

</DeckBox>

## On real genomes, accuracy <DeckBox tag="span" class="red">falls by ancestry</DeckBox>

<DeckBox class="three-col content s51">

<DeckBox class="card">

<DeckBox class="s47">

72%
{.bare}

</DeckBox>

<DeckBox class="s48">

European\
&#8203;<DeckBox tag="span" class="muted">Corpas family</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="s49">

51%
{.bare}

</DeckBox>

<DeckBox class="s48">

Latin American\
&#8203;<DeckBox tag="span" class="muted">Peruvian Genome Project</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="s50">

40%
{.bare}

</DeckBox>

<DeckBox class="s48">

East African\
&#8203;<DeckBox tag="span" class="muted">Uganda Genome Resource</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

Curated accuracy of \~96% <DeckBox tag="span" class="red">does not transfer</DeckBox> to real diplotypes from over 7,000 individuals, and unguarded interpretation degrades along an ancestry gradient. <DeckBox tag="span" class="green">Executing the skill removes the gradient.</DeckBox> Validation is also an equity problem.
{.gap .center .s52}

</DeckSlide>

<DeckSlide :n="11">

<DeckBox class="section-label">

Live demo
{.bare}

</DeckBox>

## Ask a real genome, <DeckBox tag="span" class="green">live</DeckBox>

<DeckBox tag="iframe" class="s53" src="https://conversational.clawbio.ai/#demo" title="Conversational Genome live demo" loading="lazy"></DeckBox>

<DeckBox class="fig-caption">

Every answer is executed live by the ClawBio <DeckBox tag="span" class="green">pharmgx-reporter v0.2.0</DeckBox> skill on the openly published Corpasome, not generated by a model. [conversational.clawbio\.ai](https://conversational.clawbio.ai){.s54}
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

<DeckBox class="section-label">

Closing thesis
{.bare}

</DeckBox>

## Five Principles for <DeckBox tag="span" class="green">Responsible Agentic Genomics</DeckBox>

<DeckBox class="s58">

<DeckBox class="s57">

<DeckBox class="s55">

01
{.bare}

</DeckBox>

<DeckBox class="s56">

Domain expertise is irreducible
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s57">

<DeckBox class="s55">

02
{.bare}

</DeckBox>

<DeckBox class="s56">

Validation proportional to consequence
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s57">

<DeckBox class="s55">

03
{.bare}

</DeckBox>

<DeckBox class="s56">

Transparency is non-negotiable
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s57">

<DeckBox class="s55">

04
{.bare}

</DeckBox>

<DeckBox class="s56">

Skills testable by design
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s57">

<DeckBox class="s55">

05
{.bare}

</DeckBox>

<DeckBox class="s56">

Equity must be engineered
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s61">

<DeckBox class="s59">

THE CENTRAL THESIS
{.bare}

</DeckBox>

Agentic genomics shifts the bottleneck from <DeckBox tag="span" class="muted">pipeline construction</DeckBox> to <DeckBox tag="span" class="green">validation</DeckBox>. A plain-text skill specification can satisfy two of three clinical-grade requirements; <DeckBox tag="span" class="green">external multi-site validation is the open work</DeckBox>.
{.s60}

</DeckBox>

Corpas, Fatumo, Guio. _Cell Genomics_ (in revision), 2026 · Corpas, Iacoangeli, Bourdenx, Aldraimli, Skene, Fatumo, Guio. _Trustworthy agentic genomics through versioned skill libraries_. bioRxiv 2026, doi:10.64898/2026.06.11.731523.
{.small .muted .s62}

<DeckBox class="notes">

Close on the central thesis, not on a pitch. Read the principles, then the closing line. The question is no longer whether agentic genomics will be adopted; it is whether the field will establish the standards required to make it trustworthy before it becomes ubiquitous. TIMING: 2 min, leaving 5 to 7 min Q&amp;A within the 30-min recorded slot.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="section-label">

Keep in touch
{.bare}

</DeckBox>

## Stay in the <DeckBox tag="span" class="green">ClawBio</DeckBox> loop

<DeckBox class="s71">

<DeckBox class="s19">

<DeckBox class="s64">

![QR code to subscribe to the ClawBio events calendar on Luma](/docs/presentations/kcl-hackathon-agentic-genomics-2026/figures/luma-qr.png){.s63}
{.bare}

</DeckBox>

<DeckBox class="s65">

Subscribe to events
{.bare}

</DeckBox>

<DeckBox class="s66">

Hackathons &amp; workshops
{.bare}

</DeckBox>

<DeckBox class="s68">

`luma.com/ClawBio`{.s67}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s19">

![QR code to join the ClawBio Hackathon WhatsApp group](/docs/presentations/kcl-hackathon-agentic-genomics-2026/figures/whatsapp-qr.png){.s69}
{.bare}

<DeckBox class="s70">

Join the WhatsApp group
{.bare}

</DeckBox>

<DeckBox class="s66">

Scan with the WhatsApp camera
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

Build with us: `github.com/ClawBio/ClawBio`{.s24} · `clawbio.ai`{.s67}
{.gap .center .s72}

<DeckBox class="notes">

Logistical outro after the thesis. Two ways to stay connected: the Luma calendar for future hackathons and workshops, and the WhatsApp group for today's cohort. Leave this slide up during Q&amp;A so people can scan both.
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
