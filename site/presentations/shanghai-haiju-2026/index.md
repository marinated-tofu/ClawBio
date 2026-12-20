---
title: 'ClawBio — Shanghai Haiju Yingcai 2026'
description: 'ClawBio: the open standard for biological AI skills. Tiered validation for clinical-grade genomics.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/shanghai-haiju-2026.css'
</script>

<SlideDeck :total="8" class="cb-deck--shanghai-haiju-2026">

<DeckSlide :n="0" id="slide-0">

<DeckBox class="award-badge">

🏆 AI UK Agent Gold Prize Winner
{.bare}

</DeckBox>

![ClawBio](/docs/assets/clawbio-logo.jpeg){.s1}
{.bare}

<DeckBox class="title-brand">

ClawBio
{.bare}

</DeckBox>

**The open standard for biological AI skills.**\
A community-driven library where domain experts across 3 continents\
encode, share, and validate agent-discoverable genomics skills.
{.title-hook}

Defining how biological skills are shared, verified, and trusted.
{.title-sub}

<DeckBox class="stats-row">

<DeckBox class="stat">

<DeckBox class="stat-num">

724
{.bare}

</DeckBox>

<DeckBox class="stat-label">

GitHub Stars
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

46
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

3
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Continents
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="stat-num">

1,162
{.bare}

</DeckBox>

<DeckBox class="stat-label">

Tests
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s2">

Manuel Corpas · clawbio\.ai · Life &amp; Health Track · Haiju Yingcai 2026
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1" id="slide-1">

<DeckBox class="label">

The Paradigm Shift
{.bare}

</DeckBox>

## Genomics has entered the <DeckBox tag="span" class="em">agentic era.</DeckBox> {.title}

<DeckBox class="card-grid">

<DeckBox class="card">

<DeckBox class="card-icon">

📄
{.bare}

</DeckBox>

<DeckBox class="card-heading">

Before: code production
{.bare}

</DeckBox>

<DeckBox class="card-body">

Researchers write code, configure tools, run pipelines, interpret results. The bottleneck is **building the analysis**{.s3}. Only bioinformaticians can participate.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card s5">

<DeckBox class="card-icon">

🤖
{.bare}

</DeckBox>

<DeckBox class="card-heading">

Now: agents execute
{.bare}

</DeckBox>

<DeckBox class="card-body">

AI agents discover skills, plan multi-step analyses, execute them, and adapt when things fail. The researcher describes intent in **natural language**{.s4}.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="card-icon">

⚠️
{.bare}

</DeckBox>

<DeckBox class="card-heading">

New bottleneck: validation
{.bare}

</DeckBox>

<DeckBox class="card-body">

Agents produce results faster than humans can verify them. **Silent degradation to plausible-looking errors**{.s6} is the defining risk of this era.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s7">

The bottleneck has shifted from **production to judgement**{.s3}. The field needs infrastructure for **trust**{.s4}.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2" id="slide-2">

<DeckBox class="label">

The Community
{.bare}

</DeckBox>

## Domain experts encode knowledge. <DeckBox tag="span" class="em">Agents discover and run it.</DeckBox> {.title}

<DeckBox class="card-grid">

<DeckBox class="card">

<DeckBox class="card-icon">

🌐
{.bare}

</DeckBox>

<DeckBox class="card-heading">

3 continents contributing
{.bare}

</DeckBox>

<DeckBox class="card-body">

Wet-lab biologists with limited coding experience contribute functional, tested skills using LLMs as the programming intermediary. **Domain experts encode knowledge without becoming software engineers.**{.s3}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card s5">

<DeckBox class="card-icon">

🔍
{.bare}

</DeckBox>

<DeckBox class="card-heading">

Agent-discoverable via SKILL.md
{.bare}

</DeckBox>

<DeckBox class="card-body">

Each skill has a natural-language specification (SKILL.md) that lets any AI agent **discover**{.s4} the right skill, understand its requirements, and invoke it without human configuration.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="card-icon">

🛠
{.bare}

</DeckBox>

<DeckBox class="card-heading">

The semantic layer
{.bare}

</DeckBox>

<DeckBox class="card-body">

Skills encapsulate the domain expert's decisions: parameter rationale, expected failure modes, test data for verification. They **complement**{.s3} Galaxy, Nextflow, and nf-core, not replace them.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s8">

A qualitatively new model: **domain experts encode their knowledge into agent-executable modules**{.s3} without needing to become software engineers. ClawBio is the **largest open-source bio skill community**{.s4}.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3" id="slide-3">

<DeckBox class="label">

The Core Problem
{.bare}

</DeckBox>

## Skills can be shared faster than they can be <DeckBox tag="span" class="em s6">audited.</DeckBox> {.title}

<DeckBox class="card-grid">

<DeckBox class="card">

<DeckBox class="card-icon">

💥
{.bare}

</DeckBox>

<DeckBox class="card-heading">

Silent degradation
{.bare}

</DeckBox>

<DeckBox class="card-body">

A skill given an empty input file silently returned "all normal" results, including recommended dosages for **51 drugs**{.s6}. Discovered by an external auditor, not automated testing.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="card-icon">

🧠
{.bare}

</DeckBox>

<DeckBox class="card-heading">

Hallucination risk
{.bare}

</DeckBox>

<DeckBox class="card-body">

Agents can fabricate gene-disease associations, cite non-existent references, or generate variant annotations that conflate unrelated loci. **Confident but wrong.**{.s3}
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="card">

<DeckBox class="card-icon">

📈
{.bare}

</DeckBox>

<DeckBox class="card-heading">

Convergent failure
{.bare}

</DeckBox>

<DeckBox class="card-body">

CellAtria (AstraZeneca), AutoBA, Bio-Copilot, and ClawBio all independently discovered the same pattern: **plausible-looking errors that pass basic checks**{.s6}.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s9">

Agentic genomics lowers the barrier to **producing**{.s3} analyses. It does not lower the barrier to **evaluating**{.s3} them. Patient data demands a structured response.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4" id="slide-4">

<DeckBox class="label">

The Solution
{.bare}

</DeckBox>

## Tiered validation: from research to <DeckBox tag="span" class="em">clinical grade.</DeckBox> {.title}

<DeckBox class="tier-row">

<DeckBox class="tier-card s12">

<DeckBox class="tier-badge s10">

Tier 1
{.bare}

</DeckBox>

<DeckBox class="tier-heading">

Research-grade
{.bare}

</DeckBox>

<DeckBox class="tier-body">

- → Unit tests, adversarial inputs
- → Empty files, malformed data, edge cases
- → Community review encouraged
- → False positives tolerable if caught during interpretation
  {.s11}

</DeckBox>

</DeckBox>

<DeckBox class="tier-card s15">

<DeckBox class="tier-badge s13">

Tier 2
{.bare}

</DeckBox>

<DeckBox class="tier-heading s14">

Benchmarked
{.bare}

</DeckBox>

<DeckBox class="tier-body">

- → Validated on public reference datasets (GIAB, scRNA-seq benchmarks)
- → Published metrics with confidence intervals
- → Reproducible across environments
- → Independent benchmarking required
  {.s11}

</DeckBox>

</DeckBox>

<DeckBox class="tier-card s17">

<DeckBox class="tier-badge s16">

Tier 3 ✓
{.bare}

</DeckBox>

<DeckBox class="tier-heading s4">

Clinical-grade 🏆
{.bare}

</DeckBox>

<DeckBox class="tier-body">

- → External multi-site validation
- → FDA/EMA regulatory alignment
- → Signed reproducibility bundles
- → BioCompute Object audit trails
- → CLIA/CAP compliance ready
- → **Verification badge issued**{.s4}
  {.s11}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s18">

Platforms must **enforce tier boundaries**{.s3}: research-grade skills cannot be used in clinical contexts without explicit override. The badge is the trust signal.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5" id="slide-5">

<DeckBox class="label">

The Business
{.bare}

</DeckBox>

## Open community. <DeckBox tag="span" class="em">Verified trust layer.</DeckBox> {.title}

<DeckBox class="s23">

<DeckBox class="s21">

<DeckBox class="s19">

Open (free forever)
{.bare}

</DeckBox>

<DeckBox class="s20">

✓ Skill library: open source, MIT licence\
✓ SKILL.md specification: community-governed\
✓ Agent discovery and execution\
✓ Research-grade validation tools\
✓ Community contributions and review
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s22">

<DeckBox class="s19">

Verified (revenue)
{.bare}

</DeckBox>

<DeckBox class="s20">

🏆 **Clinical-grade verification badge**{.s4}\
🏆 Multi-site concordance testing\
🏆 Signed reproducibility bundles\
🏆 CLIA/CAP compliance documentation\
🏆 Regulatory audit trail generation\
🏆 Enterprise SLA and support
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s25">

<DeckBox class="s24">

The model: **Red Hat for biology.**{.s4} The community builds and shares freely. The business provides the verification, compliance, and trust layer that clinical labs and pharma companies require before deploying agent-driven genomics on patient data.
{.bare}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="6" id="slide-6">

<DeckBox class="label">

Traction
{.bare}

</DeckBox>

## The community is already building. <DeckBox tag="span" class="em">Organically.</DeckBox> {.title}

<DeckBox class="traction-grid">

<DeckBox class="traction-card s5">

<DeckBox class="traction-num">

724
{.bare}

</DeckBox>

<DeckBox class="traction-label">

GitHub Stars
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

\+100/month, zero marketing
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

719
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Event Registrations
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

single virtual event, Apr 22
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card">

<DeckBox class="traction-num">

4
{.bare}

</DeckBox>

<DeckBox class="traction-label">

Hackathons
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

Imperial, Westminster, Madrid, virtual
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="traction-card s27">

<DeckBox class="traction-num s26">

Gold
{.bare}

</DeckBox>

<DeckBox class="traction-label">

AI UK Agent Prize
{.bare}

</DeckBox>

<DeckBox class="traction-sub">

top European hackathon
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s29">

<DeckBox class="s28">

<DeckBox>

✓ Contributors from Europe, Africa, Latin America
{.bare}

</DeckBox>

<DeckBox>

✓ Cell Genomics Perspective paper (under review)
{.bare}

</DeckBox>

<DeckBox>

✓ Wet-lab biologists contributing skills via LLMs
{.bare}

</DeckBox>

<DeckBox>

✓ LLM-UKB accepted at PLOS Computational Biology
{.bare}

</DeckBox>

<DeckBox>

✓ External adversarial audit by independent developer
{.bare}

</DeckBox>

<DeckBox>

✓ Co-authors: UK, Uganda, Peru
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="7" id="slide-7">

<DeckBox class="label">

Team &amp; Ask
{.bare}

</DeckBox>

## Setting the standard for <DeckBox tag="span" class="em">trusted biological AI.</DeckBox> {.title}

<DeckBox class="s40">

<DeckBox class="s33">

<DeckBox class="s30">

Manuel Corpas, PhD
{.bare}

</DeckBox>

<DeckBox class="s31">

→ 20+ years in bioinformatics and genomics\
→ Former EMBL-EBI team lead\
→ Created BioJS (180K+ stars as OpenClaw)\
→ First published personal genome interpretation\
→ AI UK Agent Gold Prize (2026)\
→ University of Westminster
{.bare}

</DeckBox>

<DeckBox class="s32">

**Co-authors:**{.s3}\
Segun Fatumo (MRC/UVRI Uganda, QMUL)\
Heinner Guio (UTEC, Lima, Peru)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s39">

<DeckBox class="s36">

<DeckBox class="s34">

Shanghai Landing
{.bare}

</DeckBox>

<DeckBox class="s35">

Seeking **clinical partners**{.s3} to pilot the verification badge on patient-facing genomic skills. Shanghai's biotech ecosystem and data sovereignty alignment make it ideal for the Asia-Pacific clinical-grade rollout.
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s38">

<DeckBox class="s37">

The Opportunity
{.bare}

</DeckBox>

<DeckBox class="s35">

ClawBio has the potential to define **the global standard**{.s3} for how biological AI skills are shared, verified, and deployed. The community builds the commons. The verification layer builds the business.
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s43">

[⭐ GitHub](https://github.com/ClawBio/ClawBio){.s41} [🌎 clawbio\.ai](https://clawbio.ai){.s42} [📖 docs.clawbio\.ai](https://docs.clawbio.ai){.s41}
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
