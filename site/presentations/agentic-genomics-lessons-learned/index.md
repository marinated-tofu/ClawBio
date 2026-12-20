---
title: 'Agentic Genomics | ClawBio Hackathon #2'
description: 'Slides: Agentic Genomics | ClawBio Hackathon #2.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/agentic-genomics-lessons-learned.css'
</script>

<SlideDeck :total="7" class="cb-deck--agentic-genomics-lessons-learned">

<DeckSlide :n="0">

<DeckBox class="pill green">

ClawBio Hackathon #2 · April 2026
{.bare}

</DeckBox>

# Agentic _Genomics_

Lessons learned building AI agents for bioinformatics
{.hero-sub}

Cameron Lloyd · ClawBio
{.hero-meta}

</DeckSlide>

<DeckSlide :n="1">

## Does this feel familiar?

<DeckBox class="quote fragment">

"Every time I open social media, someone's posted about AI agents. I don't know where to start."

</DeckBox>

<DeckBox class="timeline s1">

<DeckBox class="timeline-item fragment">

<DeckBox class="timeline-dot" />

Social media → YouTube → documentation → repeat

</DeckBox>

<DeckBox class="timeline-item fragment">

<DeckBox class="timeline-dot" />

Always reading. Always _about to start_.

</DeckBox>

</DeckBox>

Stop scrolling <DeckBox tag="span" class="green">and</DeckBox> start building.
{.fragment .s2}

</DeckSlide>

<DeckSlide :n="2">

## How did I get here?

<DeckBox class="timeline s5">

<DeckBox class="timeline-item">

<DeckBox class="timeline-dot" />

Scientist by training → bioinformatician &amp; data engineer

</DeckBox>

<DeckBox class="timeline-item">

<DeckBox class="timeline-dot" />

Advocate for automation, reproducibility, FAIR data

</DeckBox>

<DeckBox class="timeline-item">

<DeckBox class="timeline-dot" />

Saw an advert for the first ClawBio hackathon. Skeptical, naturally.

</DeckBox>

<DeckBox class="timeline-item">

<DeckBox class="timeline-dot" />

In an hour, I was able to take an idea to an MVP. Something clicked.

</DeckBox>

<DeckBox class="timeline-item">

<DeckBox class="timeline-dot s3" />

So I submitted a PR. Then another. And I haven't <DeckBox tag="s" class="s4">stopped</DeckBox> slept since.

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

## One month of contributions

<DeckBox class="card-grid s5">

<DeckBox class="card">

### Skills

&#8203;<DeckBox tag="span" class="tag">fine-mapping</DeckBox> <DeckBox tag="span" class="tag">cell-detection</DeckBox> <DeckBox tag="span" class="tag">multiqc-reporter</DeckBox> <DeckBox tag="span" class="tag">labstep</DeckBox> <DeckBox tag="span" class="tag">struct-predictor</DeckBox> <DeckBox tag="span" class="tag">protocols-io</DeckBox>

</DeckBox>

<DeckBox class="card">

### Infrastructure

&#8203;<DeckBox tag="span" class="tag">reproducibility module</DeckBox> <DeckBox tag="span" class="tag">conda-lock</DeckBox> <DeckBox tag="span" class="tag">SKILL.md template</DeckBox> <DeckBox tag="span" class="tag">PR audit</DeckBox> <DeckBox tag="span" class="tag">bot security</DeckBox> <DeckBox tag="span" class="tag">CI workflows</DeckBox>

</DeckBox>

</DeckBox>

- **27 merged PRs** in one month — nearly one a day
- So what?
  {.s6}

</DeckSlide>

<DeckSlide :n="4">

## So what?

Most biologists **don't know ClawBio exists yet.**
{.big}

<DeckBox class="card-grid three s7">

<DeckBox class="card fragment">

### 🔓 Open source

In a space full of proprietary black boxes, ClawBio is built in the open — every skill, every decision, reviewable by anyone.

</DeckBox>

<DeckBox class="card fragment">

### 💬 Challenge culture

Lowering the barrier so anyone can question an approach, flag a result, or say "this doesn't look right." Domain expertise is a contribution.

</DeckBox>

<DeckBox class="card fragment">

### 🌀 Flywheel effect

Users become contributors. Contributors build better tools. Better tools attract more users. That's how communities grow.

</DeckBox>

</DeckBox>

ClawBio is the start of a community.
{.fragment .s8}

Others are still trying to do this **in isolation.**
{.fragment .s9}

Together, we can move <DeckBox tag="span" class="green">10×</DeckBox> faster — and in the right direction.
{.fragment .s9}

</DeckSlide>

<DeckSlide :n="5">

## A few things to keep in mind

- **Respect original works.** Preserve defaults, CLI flags, output structure, and behaviour. {.fragment}
- **Cite research properly.** Make sure citations actually exist — LLMs hallucinate references. {.fragment}
- **Do not assume scientific correctness.** Validate reimplementations against original works. {.fragment}
- **Don't reinvent the wheel.** Use `/commons/` for helper functions and test fixtures. {.fragment}
- **Be aware of prompt injection.** Note this is dependent on the underlying model you use. {.fragment}
  {.s7}

<DeckBox class="fragment">

![Prompt injection via Telegram bot](/docs/presentations/agentic-genomics-lessons-learned/media/5504e6b6be.png){.s10}
{.bare}

Real prompt injection attempt via the ClawBio Telegram bot
{.s11}

</DeckBox>

Further reading: [rewrites.bio](https://rewrites.bio/){.s12} — by Seqera
{.s13}

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="pill green s14">

ClawBio Hackathon #2
{.bare}

</DeckBox>

# Let's build _agentic genomics_ together.

First-time contributor? Check the GitHub issues.
{.hero-sub .s7}

- Open an issue to claim what you're working on
- Comment on an open issue
- Audit an existing skill
- Test a skill with real, publicly-available data
- Create publication-ready figures
- Translate a skill to another language
  {.s15}

Contributions aren't always code. <DeckBox tag="span" class="green">Your domain expertise matters too.</DeckBox>
{.s16}

Unsure where to start? Just ask.
{.s17}

<DeckBox class="s18">

&#8203;<DeckBox tag="span" class="tag">github\.com/ClawBio/ClawBio</DeckBox> <DeckBox tag="span" class="tag">skills.sh</DeckBox> <DeckBox tag="span" class="tag">#clawbio</DeckBox>
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
