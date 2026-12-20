---
title: 'ClawBio — VC Pitch 2026'
description: 'ClawBio is the Hugging Face for Biology: an open-source, reproducible library of biomedical skills that any agent can run.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/vc-pitch-2026.css'
</script>

<SlideDeck :total="5" class="cb-deck--vc-pitch-2026">

<DeckSlide :n="0" id="slide-0">

![ClawBio](/docs/assets/clawbio-logo.jpeg){.s1}
{.bare}

<DeckBox class="title-brand">

ClawBio
{.bare}

</DeckBox>

**The Hugging Face for Biology.**\
An open-source, reproducible library of biomedical skills\
that any agent can run with a single command.
{.title-hook}

the execution layer for biological AI
{.title-sub}

<DeckBox class="stats-row">

<DeckBox class="stat">

<DeckBox class="stat-num">

150+
{.bare}

</DeckBox>

<DeckBox class="stat-label">

GitHub Stars
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

2,000+
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Clones
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

21
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

10 days
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Zero marketing
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="title-github">

clawbio\.ai
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1" id="slide-1">

<DeckBox class="label">

The Problem
{.bare}

</DeckBox>

## Biology is trapped in PDFs. <DeckBox tag="span" class="em">That has to change.</DeckBox> {.title}

<DeckBox class="problem-grid">

<DeckBox class="problem-card">

<DeckBox class="problem-icon">

📄
{.bare}

</DeckBox>

<DeckBox class="problem-heading">

Knowledge is disconnected
{.bare}

</DeckBox>

<DeckBox class="problem-body">

**Code, data, parameters**{.s2} — all scattered.\
Hard for humans. **Impossible for AI.**{.s3}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="problem-card">

<DeckBox class="problem-icon">

🔒
{.bare}

</DeckBox>

<DeckBox class="problem-heading">

Data cannot leave
{.bare}

</DeckBox>

<DeckBox class="problem-body">

**Genomic data stays on-device.**{.s2}\
Cloud-only = **non-starter.**{.s3}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="problem-card">

<DeckBox class="problem-icon">

🤖
{.bare}

</DeckBox>

<DeckBox class="problem-heading">

No execution layer
{.bare}

</DeckBox>

<DeckBox class="problem-body">

**Every lab reinvents the wheel.**{.s2}\
The foundational layer was **missing.**{.s3}
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s4">

ClawBio turns biomedical methods into **reusable, verifiable, local-first, agent-native skills**{.s2}.\
Instead of static papers, you get workflows that actually run.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2" id="slide-2">

<DeckBox class="label">

Live Demo · Pharmacogenomics
{.bare}

</DeckBox>

## Snap a drug. <DeckBox tag="span" class="em">Get your personalised risk.</DeckBox> {.title}

<DeckBox class="s17">

<DeckBox class="s9">

<DeckBox class="s8">

<DeckBox class="s5">

💻
{.bare}

</DeckBox>

<DeckBox class="s6">

Show terminal
{.bare}

</DeckBox>

<DeckBox class="s7">

One of 21 skills\
already available
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s10">

→
{.bare}

</DeckBox>

<DeckBox class="s9">

![Warfarin](/docs/presentations/vc-pitch-2026/media/00-00-warfarin.jpg){.s11}
{.bare}

<DeckBox class="s6">

📱 Photo of drug box
{.bare}

</DeckBox>

<DeckBox class="s12">

Pharmacy or clinic.\
Identifies drug, pulls PGx guidance,\
checks your genome.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s10">

→
{.bare}

</DeckBox>

<DeckBox class="s16">

<DeckBox class="s13">

Warfarin · High Risk
{.bare}

</DeckBox>

<DeckBox class="s15">

🚫 **AVOID** standard dose\
CYP2C9 \*1/\*3\
Reduced metabolism\
\
⚠️ Use 30–50% lower dose\
&#8203;<DeckBox tag="span" class="s14">For clinician review</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s18">

The whole workflow is **reproducible, inspectable, and executable by any agent**{.s2}.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3" id="slide-3">

<DeckBox class="label">

Traction &amp; Platform
{.bare}

</DeckBox>

## 2,000+ clones. 150+ stars. <DeckBox tag="span" class="em">10 days. No paid marketing.</DeckBox> {.title}

<DeckBox class="traction-grid">

<DeckBox class="traction-card s19">

<DeckBox class="traction-num">

2,000+
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Clones
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

people running the code
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

150+
{.bare}

</DeckBox>

<DeckBox class="traction-label">

GitHub Stars
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

organic, no marketing
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

21
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Skills
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

health equity, nutrigenomics, PGx &amp; more
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

Live
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Telegram &amp; WhatsApp
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

already deployed on two platforms
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s22">

<DeckBox class="s20">

The pull is real
{.bare}

</DeckBox>

<DeckBox class="s21">

<DeckBox>

✓ People found it organically and started using it
{.bare}

</DeckBox>

<DeckBox>

✓ External contributors already submitting code
{.bare}

</DeckBox>

<DeckBox>

✓ Community growing across 3+ countries
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s24">

Pharmacogenomics is only the first wedge. The bigger opportunity is the **platform itself**{.s23}: the infrastructure layer where developers, researchers, and healthcare teams discover, verify, and run trusted biological skills.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4" id="slide-4">

<DeckBox class="label">

The Ask
{.bare}

</DeckBox>

## Biology should run as <DeckBox tag="span" class="em">trusted, reproducible skills</DeckBox> — not PDFs. {.title}

<DeckBox class="s26">

<DeckBox class="s25">

ClawBio is building **the execution layer for biological AI**{.s2}.\
We already have early traction, a live product, and a community starting to build with us.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="bounty-grid">

<DeckBox class="bounty-card">

<DeckBox class="bounty-name">

🎯 Early traction
{.bare}

</DeckBox>

<DeckBox class="bounty-why">

2,000+ clones, 150+ stars, external contributors — all organic in 10 days. Live on Telegram and WhatsApp.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="bounty-card">

<DeckBox class="bounty-name">

🔒 Local-first by design
{.bare}

</DeckBox>

<DeckBox class="bounty-why">

Sensitive health and genomic data stays on your device. Every skill is reproducible, inspectable, and auditable.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="bounty-card">

<DeckBox class="bounty-name">

🧬 Open platform
{.bare}

</DeckBox>

<DeckBox class="bounty-why">

21 skills across pharmacogenomics, health equity, nutrigenomics and more. Developers and researchers are already building on it.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="bounty-card">

<DeckBox class="bounty-name">

🤝 What we're looking for
{.bare}

</DeckBox>

<DeckBox class="bounty-why">

The right investors, collaborators, and design partners to help make ClawBio the default platform for executable biology.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s27">

ClawBio: the execution layer for biological AI.
{.bare}

</DeckBox>

<DeckBox class="s30">

[⭐ GitHub](https://github.com/ClawBio/ClawBio){.s28} [💬 t.me/ClawBioContributors](https://t.me/ClawBioContributors){.s29} [🌎 clawbio\.ai](https://clawbio.ai){.s28}
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
