---
title: 'Agentic Genomics in Practice | Manuel Corpas (ClawBio × Genomic Intelligence)'
description: 'Slides: Agentic Genomics in Practice | Manuel Corpas (ClawBio × Genomic Intelligence).'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/agentic-genomics-gi-webinar-2026.css'
</script>

<SlideDeck :total="15" class="cb-deck--agentic-genomics-gi-webinar-2026">

<DeckSlide :n="0" class="title-slide">

![ClawBio logo](/docs/presentations/agentic-genomics-gi-webinar-2026/figures/clawbio-logo-white.png){.s1}
{.bare}

<DeckBox class="section-label">

ClawBio × Genomic Intelligence
{.bare}

</DeckBox>

# Agentic Genomics in <DeckBox tag="span" class="green">Practice</DeckBox>

<DeckBox class="subtitle">

AI agents now do real genomics work end to end. The hard part is no longer writing the code; it is trusting the result.
{.bare}

</DeckBox>

<DeckBox class="author">

Manuel Corpas
{.bare}

</DeckBox>

<DeckBox class="meta">

Senior Lecturer in Genomics, AI &amp; Data Science · University of Westminster\
Founder, ClawBio\
Webinar · ClawBio × Genomic Intelligence · 24 June 2026
{.bare}

</DeckBox>

<DeckBox class="notes">

\[0:30\] Welcome. Thank you for joining ClawBio and Genomic Intelligence. I run the first 20 minutes, the framing. Then Benjamin and the GI team take over with the live work. One line to hold onto for the whole talk: agents can now write and run the analysis. The open question is whether you can trust what they ran. Everything I show is built around that single problem.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="section-label">

Today
{.bare}

</DeckBox>

## The shape of the next 90 minutes

<DeckBox class="agenda">

<DeckBox class="row">

<DeckBox class="who">

Manuel · ClawBio
{.bare}

</DeckBox>

<DeckBox class="what">

The framing: what changed, why trust is the bottleneck, and the evidence.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="row">

<DeckBox class="who gi">

Benjamin · GI
{.bare}

</DeckBox>

<DeckBox class="what">

What the Genomic Intelligence models are and where they fit in a workflow.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="row">

<DeckBox class="who gi">

Benjamin · GI
{.bare}

</DeckBox>

<DeckBox class="what">

Live: GI skills running inside ClawBio on real, openly published genomes.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="row">

<DeckBox class="who">

Everyone
{.bare}

</DeckBox>

<DeckBox class="what">

Q&amp;A, and an open call: build your own use case on the platform in two weeks.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

For bioinformaticians, computational biologists, genomics researchers, and anyone building with AI agents in the life sciences.
{.gap .center .small .s2}

<DeckBox class="notes">

\[0:40\] Quick orientation. I take the first 20 minutes to set up the problem and show you the evidence. Then Benjamin and GI show you the models and run live scenarios inside ClawBio. We close with Q&amp;A and an open call: build something on the platform over the next fortnight and show us. Move fast here; the audience just needs to know where the handoff is.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="section-label">

The shift
{.bare}

</DeckBox>

## From retrieval to <DeckBox tag="span" class="green">autonomous execution</DeckBox>

![FIRST WAVE Information retrieval · chat · summarisation tool use, code execution SECOND WAVE Autonomous execution · multi-step planning Bottleneck: code production → validation & judgement researcher: producer → evaluator](/docs/presentations/agentic-genomics-gi-webinar-2026/media/922855f489.svg){.s3}

<DeckBox class="two-col content">

<DeckBox>

### First wave: information retrieval {.s4}

- Summarising papers, answering pathway questions, extracting structured data.
- &#8203;<DeckBox tag="span" class="muted">Useful, but incremental.</DeckBox>

</DeckBox>

<DeckBox>

### Second wave: autonomous execution {.s5}

- Agents <DeckBox tag="span" class="green">write, debug and run code</DeckBox>; connect to files, databases and tools.
- They plan multi-step analyses and adapt on intermediate results.

</DeckBox>

</DeckBox>

The researcher's role moves: <DeckBox tag="span" class="accent">producer → evaluator</DeckBox>. Dozens of independently built systems have made the same move, from isolated prompts to multi-tool pipelines with runtime decision-making.
{.gap .center .small .s6}

<DeckBox class="notes">

\[1:30\] Two waves. The first wave of LLMs in biology was retrieval: summarise this paper, answer a pathway question, pull structured data out of text. Genuinely useful, but incremental; it did not change what we could do, only how fast we read. The second wave is different in kind. Modern models write, debug and execute code, and when you connect them to a file system, databases and command-line tools, they plan multi-step analyses and adapt as intermediate results come back. The consequence: your job shifts from producing the analysis to judging it. Recent reviews catalogue dozens of these systems across genomics, single-cell, proteomics. This is a field-wide move, not one lab's claim.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

<DeckBox class="section-label">

Definition
{.bare}

</DeckBox>

## Defining <DeckBox tag="span" class="green">agentic genomics</DeckBox>

An agent that plans and executes a genomic analysis end to end: it reads the data, chooses the tools, runs them, inspects intermediate results, and revises its own plan, with a human evaluating rather than typing every command.
{.center .s7}

<DeckBox class="principle-grid s14">

<DeckBox class="principle">

#### Autonomy

Decides at runtime, not a fixed script.

</DeckBox>

<DeckBox class="principle s9">

#### Domain-constrained {.s8}

Works through validated skills, not ad-hoc code.

</DeckBox>

<DeckBox class="principle s11">

#### Self-correcting {.s10}

Diagnoses errors and re-plans.

</DeckBox>

<DeckBox class="principle s13">

#### Natural language {.s12}

Directed in plain English, not code.

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="highlight">The test: perturb an intermediate result. A genuine agent changes its strategy; a fixed pipeline does not.</DeckBox>
{.gap .center .s15}

Grounded in Corpas, Fatumo &amp; Guio, _Agentic Genomics_ (Cell Genomics, in review). Worked example: a trio exome, BWA-MEM2 flags a bad index, the agent rebuilds it and resumes, unprompted.
{.center .small .s16}

<DeckBox class="notes">

\[1:30\] Here is the working definition, and it has teeth. Four conditions, jointly necessary: the agent decides at runtime; it works through a constrained library of validated skills, not code invented on the spot; it diagnoses its own errors and re-plans; and it is directed in natural language. If a system only satisfies some of these, it is something else: workflow automation, AutoML, or a chatbot writing scripts. The clean discriminator is the perturbation test: change an intermediate result and watch. A real agent re-plans; a fixed DAG carries on regardless. Concrete instance from a trio exome in our paper: BWA-MEM2 throws an incompatible-index error mid-run, and the agent diagnoses it, rebuilds the index and resumes, no human in the loop. That self-repair is the property, not the speed.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="section-label">

The thesis
{.bare}

</DeckBox>

## From producing analyses to <DeckBox tag="span" class="green">validating</DeckBox> them. {.s17}

The bottleneck moves. Generating the analysis is no longer the hard part; <DeckBox tag="span" class="green">knowing you can trust it</DeckBox> is.
{.gap .center .s18}

<DeckBox class="notes">

\[0:40\] If I had to compress the whole Perspective into one sentence, it is this. The hard, rate-limiting step used to be building the pipeline. Agents have largely dissolved that. What they have not dissolved, what they actually make harder, is knowing the result is correct. The rest of the talk is about that gap: how it fails, what it costs, and what we do about it. Pause here.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="section-label">

The new bottleneck
{.bare}

</DeckBox>

## Failure is <DeckBox tag="span" class="red">silent, plausible, and consequential</DeckBox>

<DeckBox class="three-col gap s19">

<DeckBox class="card">

### Plausible {.red}

Formatted correctly, reads fluently: exactly what a reviewer expects to see.

</DeckBox>

<DeckBox class="card">

### Confident {.orange}

States a wrong answer in the same tone as a right one. No flag, no uncertainty.

</DeckBox>

<DeckBox class="card">

### Consequential {.accent}

The failure is a missed cancer gene or a wrong dose, not a 404. And it scales.

</DeckBox>

</DeckBox>

<DeckBox class="s22">

<DeckBox class="s20">

ILLUSTRATIVE
{.bare}

</DeckBox>

A healthy 32-year-old's exome is screened. The agent calls a pathogenic <DeckBox tag="span" class="red">BRCA1</DeckBox> frameshift <DeckBox tag="span" class="muted">"likely benign"</DeckBox>, with a clean report, a citation, and <DeckBox tag="span" class="red">no flag</DeckBox>. She is never offered screening. The first sign is <DeckBox tag="span" class="red">stage IV cancer</DeckBox>. Nothing crashed.
{.s21}

</DeckBox>

A confident, plausible, wrong answer is worse than no answer. <DeckBox tag="span" class="green">Safe uncertainty beats confident hallucination.</DeckBox>
{.gap .center .s23}

<DeckBox class="notes">

\[1:40\] Why is validation the hard part? Because of how agents fail. The output is plausible: well formatted, fluent, exactly what you expected. It is confident: a wrong answer in the same tone as a right one, no hedge, no flag. And in our domain it is consequential: not a broken web page, a missed cancer gene or a wrong drug dose. The box is labelled illustrative, deliberately: a constructed scenario, not a case I observed. A BRCA1 frameshift quietly downgraded to likely benign: clean report, real-looking citation, no flag, no screening offered. Nothing crashes. Now imagine that across ten thousand genomes overnight. The next slide is not illustrative. It actually happened.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="section-label">

Not hypothetical
{.bare}

</DeckBox>

## A real silent failure, <DeckBox tag="span" class="green">caught and fixed in public</DeckBox>

<DeckBox class="three-col gap s19">

<DeckBox class="card">

### The bug {.red}

An empty input file, no genomic data at all, was fed to a ClawBio pharmacogenomic skill.

It returned a clean "all normal" report, with recommended doses for <DeckBox tag="span" class="red">51 drugs</DeckBox>. No error. No flag.
{.s24}

</DeckBox>

<DeckBox class="card">

### The audit {.orange}

In the first weeks of release, a computational biologist stress-tested the library in the open.

The silent failure was found, reported, and <DeckBox tag="span" class="orange">disclosed publicly</DeckBox>, not quietly patched.
{.s24}

</DeckBox>

<DeckBox class="card">

### The fix {.green}

Empty, malformed and content-free inputs now halt with an explicit error and a non-zero exit.

A silent degradation became a <DeckBox tag="span" class="green">loud, diagnosable failure</DeckBox> (re-tested 2 Jun 2026).
{.s24}

</DeckBox>

</DeckBox>

This is the governance layer of validation: <DeckBox tag="span" class="accent">open audit → public disclosure → a fix that fails loudly</DeckBox>. The pattern is the point, not the skill.
{.gap .center .s25}

<DeckBox class="notes">

\[1:40\] This one is real and documented in the paper. A ClawBio pharmacogenomic skill was handed an empty file, literally no genomic data. Instead of refusing, it returned a tidy, all-normal report, including dosing for fifty-one drugs. No crash, no warning. That is the silent-failure mode in the flesh. What matters is what happened next: a computational biologist stress-testing the library in the open found it and disclosed it publicly, not a quiet patch. The fix: empty, malformed and content-free inputs now halt with an explicit format error and a non-zero exit. We re-ran the perturbation on the current release in June; it fails loudly every time. The lesson is not about one skill; it is that the governance loop, open audit and a loud fix, is a first-class part of validation. Closed development would have hidden this. Open development caught it.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

## Claw<DeckBox tag="span" class="green">Bio</DeckBox> {.s26}

An open, agent-native skill library for bioinformatics · <DeckBox tag="span" class="muted">open-source · local-first · reproducible</DeckBox>
{.s27}

<DeckBox class="stat-grid s29">

<DeckBox class="stat">

<DeckBox class="num">

90
{.bare}

</DeckBox>

<DeckBox class="label">

open skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num">

48
{.bare}

</DeckBox>

<DeckBox class="label">

contributors
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s28">

218
{.bare}

</DeckBox>

<DeckBox class="label">

forks
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s28">

\~1k
{.bare}

</DeckBox>

<DeckBox class="label">

GitHub stars
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="highlight">The adoption signal that matters: within weeks, wet-lab biologists with little coding experience were contributing tested, working skills, using the LLM as the programming intermediary.</DeckBox>
{.center .s30}

<DeckBox class="three-col s31">

<DeckBox class="card">

### A skill is a contract {.accent}

A plain-text `SKILL.md` plus code: what it does, what it needs, the steps the agent must follow.

</DeckBox>

<DeckBox class="card">

### The connecting layer {.accent}

Links agents to genomic databases, clinical knowledge and validation workflows.

</DeckBox>

<DeckBox class="card">

### Open and auditable {.accent}

Anyone can write, audit and reuse skills. The aim is a trust layer for agentic genomics.

</DeckBox>

</DeckBox>

`github.com/ClawBio/ClawBio`{.s32} · models, including Genomic Intelligence's, plug in as skills; what is auditable is the SKILL.md contract and the execution trace.
{.center .small .s33}

<DeckBox class="notes">

\[1:30\] So what is ClawBio? An open, agent-native skill library for bioinformatics: open-source, local-first, reproducible. I will show numbers but be honest about which mean anything. Stars and forks are attention, not use; they are in grey for a reason. The signal I care about is the middle line: within weeks of release, wet-lab biologists with little coding experience were contributing tested, working skills, using the model as their programming intermediary. Domain experts encoding knowledge directly, which is the whole point. The mechanism is the bottom three: a skill is a contract, a plain-text SKILL.md plus code stating what it does, needs, and the steps to follow; it is the connecting layer; it is auditable. On openness, and this matters before Benjamin speaks: GI's models plug in as skills inside this library. What is open and auditable is the contract and the execution trace; the trust story lives there, around whatever model sits in the middle.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="section-label">

The evidence
{.bare}

</DeckBox>

## Can a plain-text skill reach <DeckBox tag="span" class="green">reliable execution</DeckBox>?

Pharmacogenomics, the one corner with clean ground truth (CPIC). <DeckBox tag="span" class="green">44,550 scored evaluations</DeckBox> across frontier models, three conditions.
{.center .s34}

<DeckBox class="s38">

<DeckBox class="stat s36">

<DeckBox class="num s35">

80\.6%
{.bare}

</DeckBox>

<DeckBox class="label">

Free prompt\
&#8203;<DeckBox tag="span" class="muted">no specification</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s37">

→
{.bare}

</DeckBox>

<DeckBox class="stat s36">

<DeckBox class="num s10">

95\.5%
{.bare}

</DeckBox>

<DeckBox class="label">

Skill reasoning\
&#8203;<DeckBox tag="span" class="muted">guideline loaded</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s37">

→
{.bare}

</DeckBox>

<DeckBox class="stat s36">

<DeckBox class="num s8">

100%
{.bare}

</DeckBox>

<DeckBox class="label">

Skill execution\
&#8203;<DeckBox tag="span" class="muted">deterministic, by construction</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="green">100% is not the model getting smarter</DeckBox>; it is the model removed from the answer. Correctness is constrained by architecture, not by a better prompt.
{.gap .center .s39}

<DeckBox class="notes">

\[1:50\] Does a plain-text skill buy you anything? Here is the evidence, and I want to be precise because this number gets misread. We took pharmacogenomics, deliberately, because it is the one corner of genomics with an authoritative ground truth, the CPIC guidelines, and ran 44,550 scored evaluations across frontier models in three conditions. Free prompt: about 81%. Guideline as reasoning context: 95.5%. Skill executes the guideline deterministically: 100%. The honest reading of that 100%: not the model becoming cleverer, the model taken out of the answer. The deterministic skill applies CPIC logic the same way every time; correctness is constrained by architecture, not by asking nicely. And note the scope: this is PGx, where truth is tabulated. Alignment and variant calling have no CPIC, which is exactly why the framework I show in a moment matters.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

<DeckBox class="section-label">

The counterintuitive result
{.bare}

</DeckBox>

## The right guideline made the model <DeckBox tag="span" class="red">more dangerous</DeckBox>

![YOU ADD The correct CPIC guideline as free-text context most cases a minority ✓ Average accuracy went up the headline number looks better ✗ Previously SAFE answers flipped to confident, and WRONG a brand-new failure mode the average hides THE SURPRISE](/docs/presentations/agentic-genomics-gi-webinar-2026/media/4e2036a586.svg){.s40}

Trust is <DeckBox tag="span" class="green">architectural</DeckBox>: it comes from deterministic, auditable, model-invariant execution, not from a better prompt.
{.gap .center .s41}

<DeckBox class="notes">

\[1:20\] The result that should give everyone pause, found only because we scored at scale. Give the model the correct guideline as context and average accuracy goes up; the headline improves, most cases get better. But underneath the average, a minority of previously safe answers flipped to confident and wrong. Adding the right information created a new failure mode the average concealed. This is why I do not trust prompt-level fixes for consequential work: a better prompt can raise the mean and quietly introduce new, fluent, hard-to-catch errors. Trust has to be architectural: deterministic, auditable, the same regardless of model. That is the bridge to the most important slide, because this gets worse the moment you leave curated European data.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="section-label">

The headline
{.bare}

</DeckBox>

## On real genomes, accuracy <DeckBox tag="span" class="red">falls by ancestry</DeckBox>

![0% 50% 100% ≈100% for every ancestry when the skill is executed ~96% Curated cases (what the paper reports) 72% European Corpas family 51% Latin American Peruvian Genome Project 40% East African Uganda Genome Resource the gradient: accuracy falls with distance from the European reference](/docs/presentations/agentic-genomics-gi-webinar-2026/media/16438aac62.svg){.s42}

Curated \~96% <DeckBox tag="span" class="red">does not transfer</DeckBox> to real diplotypes from 7,000+ individuals; error grows with distance from the European reference. <DeckBox tag="span" class="green">Executing the skill removes the gradient.</DeckBox> Validation is an equity problem.
{.gap .center .s43}

<DeckBox class="notes">

\[2:00\] The slide I would build the whole talk around. That curated 96% is measured on clean, curated cases. Run the same skill on real diplotypes from over seven thousand actual people and it collapses, and it collapses by ancestry. European, 72%. Latin American, from the Peruvian Genome Project, 51%. East African, from the Uganda Genome Resource, 40%. Accuracy falls with distance from the European reference the tools were built on. This is not an ethics footnote; it is a correctness result. An agent left to its defaults reaches for the most abundant European resources and silently inherits this gradient, at scale. The green line: when the skill executes deterministically, every ancestry returns to roughly 100%. The fix for the equity gap and the fix for the trust gap are the same fix. Equity has to be engineered, not declared.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

<DeckBox class="section-label">

So what do we do
{.bare}

</DeckBox>

## Validation <DeckBox tag="span" class="green">proportional to consequence</DeckBox>

<DeckBox class="three-col gap s19">

<DeckBox class="card">

### Research-grade {.accent}

Hypothesis exploration
{.s44}

Unit tests; adversarial inputs (empty, malformed, edge cases); researcher reviews every output.

</DeckBox>

<DeckBox class="card">

### Benchmarked {.orange}

Publishable analyses
{.s44}

Validated on public reference sets (GIAB, curated atlases); metrics with CIs; documented failure modes.

</DeckBox>

<DeckBox class="card">

### Clinical-grade {.green}

Patient care, diagnostics
{.s44}

External multi-site validation; signed reproducibility bundles; audit trails; regulatory + CLIA/CAP.

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="red">Today, every surveyed system sits at research-grade.</DeckBox> None has published the external evidence the clinical tier demands; that gap is itself the finding.
{.gap .center .s45}

<DeckBox class="notes">

\[1:40\] So what do we do? Not abandon agents: calibrate scrutiny to consequence. Three tiers. Research-grade: exploration, where you need unit tests, adversarial inputs (the empty file from slide seven) and a human reading every output. Benchmarked: publishable work, validation on public reference sets like Genome in a Bottle, metrics with confidence intervals, documented failure modes. Clinical-grade: patient care, external multi-site validation, signed reproducibility bundles, audit trails, regulatory alignment, CLIA and CAP. The uncomfortable part, applying to ClawBio too: every system we surveyed, ours included, currently sits at research-grade. None has published the external multi-site evidence the clinical tier requires. That is the finding. The field generates analyses far faster than the evidence to trust them in consequential settings. The job is to close that distance, tier by tier.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

<DeckBox class="section-label">

What to remember
{.bare}

</DeckBox>

## Three things to take away

<DeckBox class="three-col gap s19">

<DeckBox class="card">

<DeckBox class="s46">

1
{.bare}

</DeckBox>

### The bottleneck has moved {.accent .s47}

Agents produce analyses faster than we can check them. Your scarce skill is now judgement, not code.

</DeckBox>

<DeckBox class="card">

<DeckBox class="s46">

2
{.bare}

</DeckBox>

### Trust is architectural {.accent .s47}

It comes from deterministic, auditable, model-invariant execution, not from a better prompt or a bigger model.

</DeckBox>

<DeckBox class="card">

<DeckBox class="s46">

3
{.bare}

</DeckBox>

### Equity is engineered, not declared {.accent .s47}

The accuracy gap across ancestries is a correctness gap. The fix is the same as the fix for trust.

</DeckBox>

</DeckBox>

Domain expertise is the one thing that cannot be automated; it is the <DeckBox tag="span" class="green">irreducible human contribution</DeckBox> to an increasingly automated science.
{.gap .center .s45}

<DeckBox class="notes">

\[1:00\] If you remember three things, these. One: the bottleneck has moved; agents produce faster than we can check, so your scarce skill is now judgement, not code. Two: trust is architectural; deterministic, auditable, model-invariant execution, not a cleverer prompt or a bigger model. Three: equity is engineered, not declared; the accuracy gap across ancestries is a correctness gap, and the fix is the same fix as for trust. Underneath all three sits the one thing that does not automate: domain expertise. That is the irreducible human contribution. With that, over to the live work.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="section-label alt">

Over to Genomic Intelligence
{.bare}

</DeckBox>

## From the framing to the <DeckBox tag="span" class="green">live work</DeckBox>

<DeckBox class="two-col content gap s50">

<DeckBox>

### Next, with Benjamin &amp; the GI team {.s48}

- What the Genomic Intelligence models are, and where they fit.
- Live scenarios: GI skills running <DeckBox tag="span" class="green">inside ClawBio</DeckBox> on real bio problems.
- Follow along in Codex; prompts and links go in the chat.

</DeckBox>

<DeckBox>

### Try it yourself, now {.s5}

- Ask a real, openly published genome questions, live: every answer executed by a ClawBio skill.
- `conversational.clawbio.ai`{.s49}
- Star the repo: `github.com/ClawBio/ClawBio`{.s32}

</DeckBox>

</DeckBox>

The point of the demos is not "the agent can run it"; it is "<DeckBox tag="span" class="green">you can trust what it ran</DeckBox>".
{.gap .center .s51}

<DeckBox class="notes">

\[0:50\] That is my framing. Over to the live work. Benjamin and the GI team show you what the Genomic Intelligence models are and where they fit, then run live scenarios: GI skills inside ClawBio on real, openly published genomes. Follow along in Codex; we will drop prompts and links in the chat. You do not have to watch passively: go to conversational.clawbio\.ai right now and ask a real genome a question; every answer is executed by a ClawBio skill, not improvised by a chatbot. Keep one test in your head: the demos are not trying to prove the agent can run it. They show you can trust what it ran. Benjamin, over to you.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="14">

<DeckBox class="section-label">

Build with us
{.bare}

</DeckBox>

## Take it further

<DeckBox class="s65">

<DeckBox class="s58">

<DeckBox class="s52">

Out now
{.bare}

</DeckBox>

<DeckBox class="s54">

![QR code to buy the book on Amazon](/docs/presentations/agentic-genomics-gi-webinar-2026/figures/book-qr.png){.s53}
{.bare}

</DeckBox>

<DeckBox class="s55">

Build an Agentic Genomics System <DeckBox tag="span" class="muted">(From Scratch)</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s56">

Paperback &amp; Kindle · 328 pages
{.bare}

</DeckBox>

<DeckBox class="s57">

Build it in your browser on a real, openly published genome: your first runnable skill in minutes, then the agents and guardrails that keep them honest.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s64">

<DeckBox class="s59">

Join the community
{.bare}

</DeckBox>

![QR code to join the ClawBio WhatsApp group](/docs/presentations/agentic-genomics-gi-webinar-2026/figures/whatsapp-qr.png){.s60}
{.bare}

<DeckBox class="s61">

WhatsApp group
{.bare}

</DeckBox>

<DeckBox class="s62">

scan with your camera
{.bare}

</DeckBox>

<DeckBox class="s63">

Hackathons &amp; workshops: `luma.com/ClawBio`{.s49}
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

Open call: ship your own use case on the platform in the next two weeks. <DeckBox tag="span" class="green">Best submissions win.</DeckBox>
{.gap .center .s66}

Try it live: `conversational.clawbio.ai`{.s32} · Build with us: `github.com/ClawBio/ClawBio`{.s49}
{.center .small .s67}

<DeckBox class="notes">

\[0:40\] Two ways to take this further while the demos run. The book, Build an Agentic Genomics System From Scratch, is hands-on; you build it in your browser on a real published genome, your first runnable skill in minutes and then the validation and guardrails that keep agents honest. Scan the left QR. Join the community on the right: WhatsApp for the conversation, Luma for hackathons and workshops. The open call stands: ship a use case on the platform in the next fortnight, and the best submissions win. Now, let's watch it run.
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
