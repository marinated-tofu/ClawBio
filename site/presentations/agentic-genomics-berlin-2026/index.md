---
title: 'Agentic Genomics | ClawBio + Nebius Hackathon Berlin'
description: 'Slides: Agentic Genomics | ClawBio + Nebius Hackathon Berlin.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/agentic-genomics-berlin-2026.css'
</script>

<SlideDeck :total="15" class="cb-deck--agentic-genomics-berlin-2026">

<DeckSlide :n="0" class="title-slide">

<DeckBox class="title-split">

<DeckBox>

<DeckBox class="eyebrow">

ClawBio + Nebius · Impact Hub Berlin
{.bare}

</DeckBox>

# Agentic Genomics

<DeckBox class="sub">

Validated skills are <DeckBox tag="span" class="green">necessary</DeckBox>, and <DeckBox tag="span" class="red">not sufficient</DeckBox>.
{.bare}

</DeckBox>

<DeckBox class="byline">

&#8203;<DeckBox tag="span" class="who">Manuel Corpas</DeckBox> <DeckBox tag="span" class="where">ClawBio · Fellow, Alan Turing Institute</DeckBox> <DeckBox tag="span" class="where">18 August 2026</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

![ClawBio + Nebius Hackathon Berlin, Tuesday 18 August 2026, Impact Hub, Rollbergstrasse 28a](/docs/presentations/agentic-genomics-berlin-2026/media/73f50378f8.svg){.tile}
{.bare}

</DeckBox>

<DeckBox class="notes-src" hidden>

Twenty minutes. The aim is not to impress you with results, it is to give you the one idea you need to build something today that is worth trusting. Every number here is from a paper submitted to Cell Genomics on Sunday, and every one of them is checkable.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="eyebrow">

The shift
{.bare}

</DeckBox>

## Two waves of LLMs in biology {.wide}

<DeckBox class="cols two">

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">First wave</DeckBox>
{.bare}

Information retrieval, chat, summarisation.

Useful, but incremental.
{.muted .small}

</DeckBox>

<DeckBox class="card is-green">

&#8203;<DeckBox tag="span" class="k">Second wave</DeckBox>
{.bare}

Autonomous execution, multi-step planning, tool use. Writes, debugs and runs code. Recovers from failure.

</DeckBox>

</DeckBox>

<DeckBox class="statement">

The bottleneck moves from producing code to <DeckBox tag="span" class="green">validating results</DeckBox>.
{.bare}

</DeckBox>

64% of this room uses coding agents daily. You already live in the second wave.
{.small .muted}

<DeckBox class="notes-src" hidden>

You already live in the second wave; 47 of the 74 people registered use coding agents every day. So the interesting question is not whether agents can write the code. It is what your job becomes when the code stops being the hard part.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="eyebrow">

Definition
{.bare}

</DeckBox>

## What makes a system <DeckBox tag="span" class="green">agentic</DeckBox> {.wide}

<DeckBox class="cols four">

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">01 Autonomy</DeckBox>
{.bare}

Run-time decisions, not a static workflow.

</DeckBox>

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">02 Domain constraint</DeckBox>
{.bare}

A library of validated skills, not ad hoc code.

</DeckBox>

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">03 Iterative refinement</DeckBox>
{.bare}

Reads intermediate results, recovers from error.

</DeckBox>

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">04 NL mediation</DeckBox>
{.bare}

You describe intent; the agent translates it to execution.

</DeckBox>

</DeckBox>

Jointly necessary, and falsifiable by the **perturbation test**: an agent that ignores a corrupted intermediate output was never agentic.
{.kicker}

<DeckBox class="notes-src" hidden>

Steal the perturbation test for your demo today. Break an intermediate output on purpose and see whether the agent notices. If it carries on regardless, you have a pipeline with a chat interface, and the judges will spot it.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

<DeckBox class="eyebrow">

The new bottleneck
{.bare}

</DeckBox>

## Silent failure, with a plausible face {.wide}

Agents produce results faster than a human can check them.
{.lead}

<DeckBox class="cols four">

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">AutoBA</DeckBox>
{.bare}

Pipelines skipping critical steps; wrong tool for the data type.

Adv. Sci. 2024
{.small .muted}

</DeckBox>

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">Single-cell agents</DeckBox>
{.bare}

Incomplete designs; inconsistent answers to identical queries.

Brief. Bioinform. 2025
{.small .muted}

</DeckBox>

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">Boiko et al.</DeckBox>
{.bare}

Protocols syntactically correct, scientifically invalid, passing execution checks.

Nature 624, 570 (2023)
{.small .muted}

</DeckBox>

<DeckBox class="card is-red">

&#8203;<DeckBox tag="span" class="k">Our own audit</DeckBox>
{.bare}

A ClawBio skill silently returned **“all normal” for 51 drugs** on an empty input file.

Independent audit, S. Kornilov
{.small .muted}

</DeckBox>

</DeckBox>

<DeckBox class="notes-src" hidden>

The last one is ours. An empty file went in and a clean bill of health came out for 51 drugs. Nothing crashed, nothing errored. That is the failure mode that matters: not the one that shouts, the one that reassures.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="eyebrow">

Framework
{.bare}

</DeckBox>

## Validation proportional to consequence {.wide}

<DeckBox class="cols three">

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">Research grade</DeckBox>
{.bare}

Hypothesis exploration. Unit tests, adversarial inputs, every output reviewed. False positives tolerable.

</DeckBox>

<DeckBox class="card is-orange">

&#8203;<DeckBox tag="span" class="k">Benchmarked</DeckBox>
{.bare}

Publishable analyses. Public references (GIAB, GeT-RM), independent benchmarking, published failure modes.

</DeckBox>

<DeckBox class="card is-green">

&#8203;<DeckBox tag="span" class="k">Clinical grade</DeckBox>
{.bare}

Patient care. Multi-centre external validation, signed reproducibility packages, CLIA/CAP.

</DeckBox>

</DeckBox>

Today you build at tier one. <DeckBox tag="span" class="mark">Knowing which tier you are at is the skill.</DeckBox>
{.kicker}

<DeckBox class="notes-src" hidden>

Nobody ships clinical-grade software by six o'clock. But a demo that knows which tier it is at, and says so out loud, beats one that quietly implies the top tier.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="eyebrow">

The library under test
{.bare}

</DeckBox>

## ClawBio {.wide}

An agent-native skill library for bioinformatics. Open source, local-first, reproducible.
{.lead}

<DeckBox class="stats four">

<DeckBox class="stat">

<DeckBox class="n">

96
{.bare}

</DeckBox>

<DeckBox class="l">

skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n plain">

1,105
{.bare}

</DeckBox>

<DeckBox class="l">

GitHub stars
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n plain">

46
{.bare}

</DeckBox>

<DeckBox class="l">

contributors
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n plain">

8,182
{.bare}

</DeckBox>

<DeckBox class="l">

Galaxy tools bridged
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

github\.com/ClawBio/ClawBio · MIT · and the artefact under test in everything that follows.
{.small .muted}

<DeckBox class="notes-src" hidden>

Live numbers this morning. The part that matters is the last line: we benchmarked our own library and published where it fails. That is the standard I would like the half-four demos to hold themselves to.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="eyebrow">

The empirical question
{.bare}

</DeckBox>

## Can a plain-text skill specification reach <DeckBox tag="span" class="green">clinical grade</DeckBox>? {.wide}

Pharmacogenomics. Genotype to phenotype to drug recommendation, with ground truth fixed by CPIC.
{.lead}

<DeckBox class="statement">

&#8203;<DeckBox tag="span" class="red">DPYD</DeckBox> rs3918290 T/T plus standard fluorouracil can kill the patient.
{.bare}

</DeckBox>

<DeckBox class="stats four">

<DeckBox class="stat">

<DeckBox class="n plain">

13,200
{.bare}

</DeckBox>

<DeckBox class="l">

evaluations
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n plain">

8
{.bare}

</DeckBox>

<DeckBox class="l">

frontier models
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n plain">

110
{.bare}

</DeckBox>

<DeckBox class="l">

CPIC Level A cases
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n plain">

5
{.bare}

</DeckBox>

<DeckBox class="l">

configurations
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

Claude Opus 4.5 · Claude Sonnet 4.5 · GPT-5.2 · GPT-4.1 · o3 · o4-mini · Gemini 2.5 Flash · DeepSeek V3 · three replicates · 21 genes
{.small .muted}

<DeckBox class="notes-src" hidden>

If authored structure does not help here, where the guideline is fixed and the consequence is measured in deaths, it is unlikely to help anywhere less structured. That is why pharmacogenomics is the test bed.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

<DeckBox class="eyebrow">

Result 1
{.bare}

</DeckBox>

## Where the correctness lives {.wide}

<DeckBox class="stats four">

<DeckBox class="stat">

<DeckBox class="n red">

62\.4%
{.bare}

</DeckBox>

<DeckBox class="l">

free generation
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n red">

55\.1%
{.bare}

</DeckBox>

<DeckBox class="l">

RAG generation
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n">

97\.0%
{.bare}

</DeckBox>

<DeckBox class="l">

authored rules, generated
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="n">

97\.3%
{.bare}

</DeckBox>

<DeckBox class="l">

authored rules, executed
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

The jump comes from <DeckBox tag="span" class="mark">authoring the decision logic</DeckBox>, not from which model applies it.
{.lead}

Recommendation accuracy, 2,640 evaluations per configuration. Execution adds determinism, bounded failure and explicit abstention, not accuracy.
{.small .muted}

<DeckBox class="notes-src" hidden>

Be careful with this one. The data do not support execution beating generation on accuracy when both use authored rules. What execution buys you is the same answer every time, and an audit trail.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="eyebrow">

Result 2 · the uncomfortable one
{.bare}

</DeckBox>

## Retrieval made it <DeckBox tag="span" class="red">less safe</DeckBox> {.wide}

<DeckBox class="figwrap">

![Recommendation accuracy and lethal-class errors across five configurations](/docs/presentations/agentic-genomics-berlin-2026/media/061cf56340.png){.fig}
{.bare}

Lethal-class errors, of 336 attempted per configuration. Free **54** → <DeckBox tag="span" class="red">**RAG 137**</DeckBox> → authored rules 23–26. 74 of the 83 extra errors are on HLA loci; HLA-B\*15:02 goes from 0 of 48 to **45 of 48**.
{.cap}

</DeckBox>

<DeckBox class="notes-src" hidden>

This is the result I would most like you to remember. Retrieval is what everyone reaches for first. Here it raised phenotype accuracy and made the system least safe exactly where the stakes were highest. Scoped finding: fourteen lethal cases, five on HLA, wide intervals. It is not a claim about RAG in general.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

<DeckBox class="eyebrow">

Result 3 · the one that should worry you
{.bare}

</DeckBox>

## Curated accuracy does not transfer to <DeckBox tag="span" class="green">real genomes</DeckBox> {.wide}

<DeckBox class="figwrap">

![Accuracy by cohort: curated benchmark versus four real cohorts](/docs/presentations/agentic-genomics-berlin-2026/media/de621756a7.png){.fig}
{.bare}

96\.4% curated · 68.2% family WGS (n=4) · 60.6% Iberian (n=93) · 53.4% Peruvian · <DeckBox tag="span" class="red">**37.2% East African**</DeckBox> (Uganda, 6,407 individuals). Same skill, same models. **“Whose genome does this fail?” is not rhetorical.**
{.cap}

</DeckBox>

<DeckBox class="notes-src" hidden>

This is Challenge 3, and it is not hypothetical. A published, benchmarked, 96 per cent skill sits at 37 per cent on East African genomes. If a team goes anywhere near this today I will be very pleased.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="eyebrow">

Result 4
{.bare}

</DeckBox>

## Two ways to be useless {.wide}

<DeckBox class="cols two">

<DeckBox class="card is-green">

&#8203;<DeckBox tag="span" class="k">The deterministic mapping</DeckBox>
{.bare}

Never wrong. Often silent.
{.lead}

Answers only where its vocabulary holds the called diplotype. Correct on every answer it emitted, in all four cohorts.

</DeckBox>

<DeckBox class="card is-red">

&#8203;<DeckBox tag="span" class="k">The agent</DeckBox>
{.bare}

Answers almost everything. Wrong on 21–41% of it.
{.lead}

Declines on 13.5% to 37.2% of states, and the rate of clinically wrong answers shows no cohort ordering at all.

</DeckBox>

</DeckBox>

<DeckBox class="statement">

A confident wrong answer is worse than an honest refusal.
{.bare}

</DeckBox>

<DeckBox class="notes-src" hidden>

Say this one slowly. Every team will build something that answers. The teams worth voting for will be able to show you the question it refused, and why it refused it.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

<DeckBox class="eyebrow">

Result 5 · practical
{.bare}

</DeckBox>

## Give the model the definitions, and <DeckBox tag="span" class="green">pick your model</DeckBox> {.wide}

<DeckBox class="figwrap">

![Coverage and accuracy by model, with and without allele definitions](/docs/presentations/agentic-genomics-berlin-2026/media/043c3f06d3.png){.fig}
{.bare}

Supplying the caller's allele-definition table moved the best model from 39.6% to 96.7% against the caller. Eight models holding the same table span **46.4% to 81.4%** against external consensus (GeT-RM), n=527 pairs per model. Structure helps every model; it does not make them equivalent.
{.cap}

</DeckBox>

<DeckBox class="notes-src" hidden>

Directly useful today. Whatever model you pick on Token Factory, giving it the vocabulary matters more than polishing the prompt. And do not assume the biggest model wins: look at where Gemini Flash sits on accuracy versus how rarely it answers.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

<DeckBox class="eyebrow">

The thesis
{.bare}

</DeckBox>

## Validated skills are <DeckBox tag="span" class="green">necessary</DeckBox> and <DeckBox tag="span" class="red">not sufficient</DeckBox> {.wide}

Authoring the decision logic takes recommendation accuracy from 62.4% to 97.0%. Executing it adds determinism, bounded failure and explicit abstention.
{.lead}

And it still reaches only 37.2% on East African genomes, still inherits every error in the input call, and still faithfully executes a tampered contract: **88 of 90 responses echoed deliberately corrupted rules**{.red}, and none reverted to the correct answer.

Corpas, Iacoangeli, Bourdenx, Aldraimli, Jabalameli, Skene, Guio, Fatumo · Cell Genomics, submitted 16 August 2026 · Zenodo 10.5281/zenodo.21905387 · tag agentic-pgx-benchmark-v2.3
{.small .muted}

<DeckBox class="notes-src" hidden>

The tampering result is the one to leave them with. If someone corrupts the skill, the model does not save you: it executes the wrong thing faithfully. That is the argument for signing and auditing skills, and it is the next piece of work.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="eyebrow">

Today
{.bare}

</DeckBox>

## The shape of what you build {.wide}

<DeckBox class="cols three">

<DeckBox class="card is-green">

&#8203;<DeckBox tag="span" class="k">Start deterministic</DeckBox>
{.bare}

Run a **ClawBio skill**. It computes an answer you can check, and tells you what it could not call. That is your ground truth for the day.

</DeckBox>

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">Add the agent</DeckBox>
{.bare}

Put a **Token Factory** model in charge of it, with **Tavily** for grounding. Now it chooses, runs, reads the output and reports.

</DeckBox>

<DeckBox class="card">

&#8203;<DeckBox tag="span" class="k">Then go further</DeckBox>
{.bare}

Call a **hosted model** as a tool, Boltz-2 or DiffDock. Chain skills. Or write a new skill and open a PR.

</DeckBox>

</DeckBox>

Any question you like: pick one of the three challenges, or bring your own and we scope it at 13:05. Public data, and being wrong has to matter.
{.kicker}

A jury picks three winners on originality, impact, and how well you use Nebius and ClawBio. The room picks a fourth, the community prize. <DeckBox tag="span" class="mark">A confident answer with an invented source scores below an honest abstention.</DeckBox>
{.small .muted}

<DeckBox class="notes-src" hidden>

The pattern matters more than the topic. Deterministic skill first, so you have something true to compare against; then the agent on top, which is where the Nebius credits go; then Rene's hosted models if your problem needs structure or docking. Challenge briefs are on the docs page, and bring-your-own is genuinely welcome.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="14">

<DeckBox class="eyebrow">

Get building
{.bare}

</DeckBox>

## The whole setup {.wide}

    1.  Link + token  →  #berlin-general on Slack
    2.  Open the link, paste the token, Connect
    3.  BioNeMo Research Agent, on Nemotron 3 Super

    4.  Paste your challenge prompt:
        docs.clawbio.ai/hackathon/berlin/tracks

Nothing to install. You drive an agent, and it reads the skills, runs them and chains them. A grounded answer costs about **1,300 tokens** and seven seconds, so your credits are not the constraint on what you attempt.
{.lead}

Ask it first what tools it actually has, then build to that. All the challenge data is ready at `docs.clawbio.ai/hackathon/berlin/data` and needs no account.
{.small .muted}

docs.clawbio\.ai/hackathon/berlin · `#berlin-help` in Slack, all day · demos at 16:30
{.small .muted}

<DeckBox class="notes-src" hidden>

You are not meant to type skill commands. Link and token are in #berlin-general on Slack, so point at the screen and make sure everyone is in that channel before you move on. Open it, paste the token, Connect, and you are in the BioNeMo Research Agent on Nemotron 3 Super. Every challenge has a prompt template on the docs page: paste it and go. Tell them to start by asking the agent what tools it actually has, because that is both good practice and the honest thing given the environment is new. Ninety-five of the ninety-six skills need no model at all; the agent is the layer above, and that is where the Nebius credits go. Data is published and needs no account. Anyone who prefers their own machine can clone and run locally, commands are in each brief. Demos at half four: a jury picks three winners on originality, impact and Nebius plus ClawBio implementation, and the room votes for the community prize.
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
