---
title: 'ClawBio Hackathon: Agentic Genomics — 19 March 2026'
description: 'ClawBio Hackathon presentation at Imperial College London. Build bioinformatics AI agent skills.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/hackathon-mar-2026.css'
</script>

<SlideDeck :total="11" class="cb-deck--hackathon-mar-2026">

<DeckSlide :n="0" id="slide-0">

<DeckBox class="s2">

![ClawBio Hackathon](https://images.lumacdn.com/cdn-cgi/image/format=auto,fit=cover,dpr=2,quality=75,width=120,height=120/event-covers/ue/48e9b48f-4f12-493c-8740-d1b7fe78b6ff.png){.s1}
{.bare}

</DeckBox>

<DeckBox class="title-brand">

Agentic Genomics
{.bare}

</DeckBox>

**Build a bioinformatics skill that any AI agent can run.**\
One afternoon. Real biology. Real code. Real impact.
{.title-hook}

Sir Michael Uren Hub, Imperial College London · 19 March 2026
{.title-sub}

<DeckBox class="stats-row">

<DeckBox class="stat">

<DeckBox class="stat-num">

444
{.bare}

</DeckBox>

<DeckBox class="stat-label">

GitHub Stars
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

3,100+
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Clones
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

28
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

3 weeks
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Since launch
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s3">

Jay Moore · Manuel Corpas · Nathan Skene · Josh Beale
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1" id="slide-1">

<DeckBox class="label">

Overview of the Day
{.bare}

</DeckBox>

## 7 hours. <DeckBox tag="span" class="em">One skill.</DeckBox> {.title}

<DeckBox class="s10">

<DeckBox class="s4">

12:00
{.bare}

</DeckBox>

<DeckBox class="s5">

Doors open, get set up
{.bare}

</DeckBox>

<DeckBox class="s6">

12:30
{.bare}

</DeckBox>

<DeckBox>

Welcome <DeckBox tag="span" class="s5">— Nathan &amp; Manuel</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s6">

12:45
{.bare}

</DeckBox>

<DeckBox>

Overview of the day <DeckBox tag="span" class="s5">— you are here</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s7">

13:15
{.bare}

</DeckBox>

<DeckBox>

Databricks <DeckBox tag="span" class="s5">— Toz Ozturk, genomics on Databricks</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s8">

13:30
{.bare}

</DeckBox>

<DeckBox>

Pizza 🍕
{.bare}

</DeckBox>

<DeckBox class="s6">

14:00
{.bare}

</DeckBox>

<DeckBox>

Guided tutorial with helpers
{.bare}

</DeckBox>

<DeckBox class="s6">

14:30
{.bare}

</DeckBox>

<DeckBox>

**Build** <DeckBox tag="span" class="s5">— solo or teams, helpers circulate</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s7">

15:30
{.bare}

</DeckBox>

<DeckBox>

Breakout tables <DeckBox tag="span" class="s5">— reproducibility, sensitive biodata, open theme</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s6">

16:30
{.bare}

</DeckBox>

<DeckBox>

**Build** <DeckBox tag="span" class="s5">— final stretch, polish SKILL.md</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s9">

17:30
{.bare}

</DeckBox>

<DeckBox>

**Show and Tell** <DeckBox tag="span" class="s5">— \~3 min per team</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s9">

18:30
{.bare}

</DeckBox>

<DeckBox>

Menti Poll &amp; wrap-up
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s14">

<DeckBox class="s13">

<DeckBox class="s11">

📖
{.bare}

</DeckBox>

**docs.clawbio\.ai/hackathon**{.s12}\
&#8203;<DeckBox tag="span" class="s5">ClawBio tutorial</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s13">

<DeckBox class="s11">

🧪
{.bare}

</DeckBox>

**Skills Cookbook**{.s12}\
&#8203;<DeckBox tag="span" class="s5">Jay Moore's agentic tutorial</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s13">

<DeckBox class="s11">

💬
{.bare}

</DeckBox>

**WhatsApp + Discord**{.s12}\
&#8203;<DeckBox tag="span" class="s5">Ask anything, anytime</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="2" id="slide-2">

<DeckBox class="label">

The Problem
{.bare}

</DeckBox>

## Biology is trapped in PDFs. <DeckBox tag="span" class="em">AI hallucinates the rest.</DeckBox> {.title}

<DeckBox class="card-grid-3">

<DeckBox class="card">

<DeckBox class="card-icon">

📄
{.bare}

</DeckBox>

<DeckBox class="card-heading">

26% reproducibility
{.bare}

</DeckBox>

<DeckBox class="card-body">

Only **1 in 4**{.s15} computational biology papers can be reproduced without emailing the authors. The rest? Broken links, wrong Python versions, hardcoded paths.\
&#8203;<DeckBox tag="span" class="s16">Garijo et al., PLOS ONE 2013; Collberg &amp; Proebsting 2016</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="card-icon">

🤖
{.bare}

</DeckBox>

<DeckBox class="card-heading">

LLMs hallucinate biology
{.bare}

</DeckBox>

<DeckBox class="card-body">

ChatGPT calls CYP2D6 \*4 _"reduced function"_. It is **no function**{.s17}. For a patient on codeine, that is the difference between pain relief and **nothing**{.s17}.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="card-icon">

🔒
{.bare}

</DeckBox>

<DeckBox class="card-heading">

Data cannot leave
{.bare}

</DeckBox>

<DeckBox class="card-body">

**Genomic data stays on-device.**{.s15} Cloud-only platforms are a non-starter. Every analysis must run locally and produce a verifiable audit trail.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="3" id="slide-3">

<DeckBox class="label">

Why This Matters
{.bare}

</DeckBox>

## These are not hypothetical risks. {.title}

<DeckBox class="s21">

<DeckBox class="card s20">

<DeckBox class="s18">

7%
{.bare}

</DeckBox>

<DeckBox class="card-heading">

CYP2D6 Poor Metabolisers
{.bare}

</DeckBox>

<DeckBox class="card-body">

Codeine gives them **zero pain relief**{.s15} but they keep getting prescribed it. \~1 in 14 people. ClawBio catches this in **under one second**{.s19} from a consumer genetic test.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card s20">

<DeckBox class="s18">

0\.5%
{.bare}

</DeckBox>

<DeckBox class="card-heading">

DPYD Variant Carriers
{.bare}

</DeckBox>

<DeckBox class="card-body">

A standard fluorouracil chemotherapy dose can be **lethal**{.s17}. Half a percent of the population. These variants are known, testable, and **actionable today**{.s19}.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="big-quote s22">

Published papers should ship as\
&#8203;<DeckBox tag="span" class="em">executable skills</DeckBox>, not PDFs.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4" id="slide-4">

<DeckBox class="label">

What You Are Building
{.bare}

</DeckBox>

## Anatomy of a <DeckBox tag="span" class="em">ClawBio skill</DeckBox> {.title}

<DeckBox class="s27">

<DeckBox class="card s23">

<DeckBox class="card-heading">

SKILL.md
{.bare}

</DeckBox>

<DeckBox class="card-body">

The contract. YAML frontmatter (name, inputs, outputs) plus three sections: **Domain Decisions**{.s15}, **Safety Rules**{.s15}, **Agent Boundary**{.s15}. This is the part that makes it a skill and not just a script.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card s24">

<DeckBox class="card-heading">

Demo Data
{.bare}

</DeckBox>

<DeckBox class="card-body">

Synthetic test data so anyone can run the skill without their own files. Never real patient data. Should exercise at least one edge case.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card s25">

<DeckBox class="card-heading">

Python Script
{.bare}

</DeckBox>

<DeckBox class="card-body">

`--input`{.s19}, `--output`{.s19}, `--demo`{.s19} flags. Reads input, runs analysis, writes a report. Paths derived from `__file__`, never hardcoded.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card s26">

<DeckBox class="card-heading">

Pull Request
{.bare}

</DeckBox>

<DeckBox class="card-body">

Fork the repo, add your skill directory, open a PR. Terminal or GitHub web interface, both work. That is your submission.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="5" id="slide-5">

<DeckBox class="label">

The Solution
{.bare}

</DeckBox>

## ClawBio: <DeckBox tag="span" class="em">the execution layer</DeckBox> for biological AI. {.title}

<DeckBox class="s28">

<DeckBox class="s5">

\# One command. 12 genes. 51 drugs. CPIC guidelines.
{.bare}

</DeckBox>

<DeckBox class="s12">

$ python3 pharmgx\_reporter.py --input my\_23andme.txt
{.bare}

</DeckBox>

{.bare}

<DeckBox class="s6">

✓ Report generated in 0.8 seconds
{.bare}

</DeckBox>

<DeckBox class="s19">

✓ 10 drugs AVOID · 20 drugs CAUTION · 21 drugs OK
{.bare}

</DeckBox>

<DeckBox class="s19">

✓ SHA-256 verified · Fully reproducible
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s31">

<DeckBox class="s13">

<DeckBox class="s29">

🏠
{.bare}

</DeckBox>

**Local-first**\
&#8203;<DeckBox tag="span" class="s30">Data never leaves your machine</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s13">

<DeckBox class="s29">

🔎
{.bare}

</DeckBox>

**Inspectable**\
&#8203;<DeckBox tag="span" class="s30">SKILL.md encodes every decision</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s13">

<DeckBox class="s29">

🔁
{.bare}

</DeckBox>

**Reproducible**\
&#8203;<DeckBox tag="span" class="s30">commands.sh + checksums.sha256</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s13">

<DeckBox class="s29">

🤖
{.bare}

</DeckBox>

**Agent-native**\
&#8203;<DeckBox tag="span" class="s30">Any AI agent can discover + run</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="6" id="slide-6">

<DeckBox class="label">

Traction · 3 weeks since launch
{.bare}

</DeckBox>

## 11,000 views. 444 stars. <DeckBox tag="span" class="em">Zero marketing.</DeckBox> {.title}

<DeckBox class="traction-grid">

<DeckBox class="traction-card s32">

<DeckBox class="traction-num">

444
{.bare}

</DeckBox>

<DeckBox class="traction-label">

GitHub Stars
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

all organic
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

3,100+
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Clones
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

645 unique cloners
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

28
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Skills
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

5 domains covered
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

70+
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Here Today
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

Imperial, KCL, Crick, UCL
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s33">

First community PR merged within **48 hours**{.s15} of launch. Presented at the London Bioinformatics Meetup, DoraHacks Imperial, and the Galaxy ML SIG. Contributors across **3 countries**{.s15}. Traffic from LinkedIn, Google, GitHub, Slack, and Teams — people are finding it and sharing it at work.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7" id="slide-7">

<DeckBox class="label">

Today's Challenge
{.bare}

</DeckBox>

## Three themes. <DeckBox tag="span" class="em">Your skill.</DeckBox> {.title}

<DeckBox class="theme-grid">

<DeckBox class="theme-card s23">

<DeckBox class="theme-num">

1
{.bare}

</DeckBox>

<DeckBox class="theme-heading">

Gaps in Genomics Tools
{.bare}

</DeckBox>

<DeckBox class="theme-body">

What analyses are still manual, brittle, or unreproducible? Build a skill that fills one of those gaps. Proteomics, clinical diagnostics, variant annotation, pathway analysis.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="theme-card s24">

<DeckBox class="theme-num">

2
{.bare}

</DeckBox>

<DeckBox class="theme-heading">

Trustworthy Agentic Approaches
{.bare}

</DeckBox>

<DeckBox class="theme-body">

How do we make AI agents safe for biology? Encode domain decisions and safety rules into SKILL.md so agents execute with proven logic, not hallucinations.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="theme-card s25">

<DeckBox class="theme-num">

3
{.bare}

</DeckBox>

<DeckBox class="theme-heading">

Accessible Complexity
{.bare}

</DeckBox>

<DeckBox class="theme-body">

Genomics data is vast and complex. Build skills that present results so clearly that a clinician, a patient, or a policy-maker can act on them.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s34">

You do not need a genomics background for every track.\
**AI engineers + domain experts = the most powerful combination.**{.s15}
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8" id="slide-8">

<DeckBox class="label">

Choose Your Track
{.bare}

</DeckBox>

## Five tracks. <DeckBox tag="span" class="em">All levels welcome.</DeckBox> {.title}

<DeckBox class="track-grid">

<DeckBox class="track-card s23">

<DeckBox class="track-letter s19">

A
{.bare}

</DeckBox>

<DeckBox class="track-name">

AI Engineers
{.bare}

</DeckBox>

<DeckBox class="track-desc">

No genomics needed. Wire public APIs (PubMed, gnomAD, ClinicalTrials.gov) into skills.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="track-card s24">

<DeckBox class="track-letter s12">

B
{.bare}

</DeckBox>

<DeckBox class="track-name">

Genomics Researchers
{.bare}

</DeckBox>

<DeckBox class="track-desc">

Wrap your existing workflows (VCF annotation, QC, DE) into reproducible skills.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="track-card s25">

<DeckBox class="track-letter s35">

C
{.bare}

</DeckBox>

<DeckBox class="track-name">

Proteomics
{.bare}

</DeckBox>

<DeckBox class="track-desc">

Zero proteomics skills exist in ClawBio. Build the first one. High impact.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="track-card s26">

<DeckBox class="track-letter s36">

D
{.bare}

</DeckBox>

<DeckBox class="track-name">

Clinical
{.bare}

</DeckBox>

<DeckBox class="track-desc">

ACMG classification, drug interactions, tumour mutational burden, rare disease matching.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="track-card s37">

<DeckBox class="track-letter s17">

E
{.bare}

</DeckBox>

<DeckBox class="track-name">

Epidemiology
{.bare}

</DeckBox>

<DeckBox class="track-desc">

Outbreak clustering, vaccine equity, AMR profiling, GBD visualisation.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s38">

Full skill ideas and step-by-step guide at **docs.clawbio\.ai/hackathon**{.s12}
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9" id="slide-9">

<DeckBox class="label">

Minimum Viable Submission
{.bare}

</DeckBox>

## What counts as <DeckBox tag="span" class="em">done</DeckBox>? {.title}

<DeckBox class="s43">

<DeckBox class="s42">

<DeckBox class="s41">

<DeckBox class="s39">

✓
{.bare}

</DeckBox>

<DeckBox>

A new `skills/your-skill/`{.s40} directory
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s41">

<DeckBox class="s39">

✓
{.bare}

</DeckBox>

<DeckBox>

**SKILL.md** with Domain Decisions, Safety Rules, Agent Boundary
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s41">

<DeckBox class="s39">

✓
{.bare}

</DeckBox>

<DeckBox>

**Synthetic demo data** (never real patient data)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s41">

<DeckBox class="s39">

✓
{.bare}

</DeckBox>

<DeckBox>

A runnable `--demo`{.s40} command that produces output
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s41">

<DeckBox class="s39">

✓
{.bare}

</DeckBox>

<DeckBox>

A **pull request** to ClawBio/ClawBio
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s44">

A focused, well-documented skill with clear domain decisions is better than an ambitious but incomplete one.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10" id="slide-10">

<DeckBox class="label">

Let's Go
{.bare}

</DeckBox>

<DeckBox class="title s45">

The best skills come from\
&#8203;<DeckBox tag="span" class="em">scratching your own itch.</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s46">

<DeckBox class="s12">

$ git clone https://github\.com/ClawBio/ClawBio.git
{.bare}

</DeckBox>

<DeckBox class="s12">

$ cd ClawBio &amp;&amp; pip3 install -r requirements.txt
{.bare}

</DeckBox>

<DeckBox class="s12">

$ python3 skills/pharmgx-reporter/pharmgx\_reporter.py --demo
{.bare}

</DeckBox>

<DeckBox class="s6">

✓ You're in. Now build something.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="link-row">

[Tutorial](https://docs.clawbio.ai/hackathon/setup/){.link-btn .link-btn-green} [Skills Cookbook](https://neurogenomics.github.io/agentic-life-sciences-tutorial/){.link-btn .link-btn-outline} [GitHub](https://github.com/ClawBio/ClawBio){.link-btn .link-btn-outline} [Discord](https://discord.gg/EEp4Neaz){.link-btn .link-btn-outline} [docs.clawbio\.ai](https://docs.clawbio.ai){.link-btn .link-btn-outline}
{.bare}

</DeckBox>

<DeckBox class="footnote">

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses.
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
