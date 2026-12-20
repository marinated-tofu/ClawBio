---
title: 'Build Your First Skill | ClawBio — KCL Hackathon'
description: 'Slides: Build Your First Skill | ClawBio — KCL Hackathon.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/kcl-hackathon-build-your-first-skill-2026.css'
</script>

<SlideDeck :total="9" class="cb-deck--kcl-hackathon-build-your-first-skill-2026">

<DeckSlide :n="0">

# Build Your First _Skill_

From zero to MVP in one afternoon
{.hero-sub}

Cameron Lloyd · ClawBio
{.hero-meta}

KCL Hackathon · 18 June 2026
{.s1}

</DeckSlide>

<DeckSlide :n="1">

## Why skills?

- You know things the agent doesn't — skills let you **teach it your expertise**
- Doing it manually works once. A skill makes it **repeatable and shareable** with your whole team
- A skill is a **folder** — a `SKILL.md` that the agent discovers, plus code, tests, and demo data
- Write it once, run it on any agent — **Claude Code**, **Codex**, **Gemini CLI**, **Cursor**, and [many more](https://agentskills.io){.s2}

ClawBio skills follow the open **Agent Skills** specification ([agentskills.io](https://agentskills.io){.s2}), originally developed by Anthropic
{.bottom-note}

</DeckSlide>

<DeckSlide :n="2">

## Working with your coding agent

You need a coding agent: **Claude Code**, **Codex**, **Gemini CLI**, or similar. They all read the project instructions.
{.s3}

- You will press **Enter** a lot. **Read what you're approving.**{.s4} The agent runs commands and edits files on your behalf — you are responsible.
- The agent will **agree with you** a lot. Push back — it often changes its mind and finds a better answer when challenged.
- `/plan`{.green} — planning before coding saves tokens, saves time, and catches bad ideas early.
- `/compact`{.blue} — long conversations cause **context rot**: the agent forgets earlier details. Compacting summarises the history so it can keep going.
  {.reveal}

</DeckSlide>

<DeckSlide :n="3">

## Get set up

[docs.clawbio\.ai/tutorials/setup](https://docs.clawbio.ai/tutorials/setup){.s2}
{.s5}

[docs.clawbio\.ai/tutorials/build-a-skill](https://docs.clawbio.ai/tutorials/build-a-skill){.s2}
{.s6}

    # 1. You need a GitHub account (github.com/join)
    #    So you can push code and open a pull request
    # 2. Fork ClawBio/ClawBio on GitHub and clone your fork
    #    Your agent works locally on your copy of the repo

Your agent can help with all of this — forking, cloning, pushing code, opening PRs.
{.s7}

</DeckSlide>

<DeckSlide :n="4">

## Plan as a team <DeckBox tag="span" class="s8">— at least 15 minutes</DeckBox> {.s9}

The most important thing today isn't the AI — it's everyone in this room. Share your domain expertise.
{.big .s10}

Before you write any code, discuss with the people around you:
{.s11}

1. **What problem does your skill solve?** <DeckBox tag="span" class="s12">One sentence. One thing done really well.</DeckBox>
2. **What goes in? What comes out?** <DeckBox tag="span" class="s12">Use open file formats. Output something another ClawBio skill can take as input.</DeckBox>
3. **What could go wrong?** <DeckBox tag="span" class="s12">Think about edge cases. Be defensive — add guardrails.</DeckBox>
   {.mission-list}

Aim for an MVP. A plan prevents scope creep. If you can't explain it in one sentence, it's too big.
{.s13}

**Do this before you touch any code.**{.s4}
{.bottom-note .s14}

</DeckSlide>

<DeckSlide :n="5">

## Not sure what to build?

You don't have to write a new skill from scratch. Pick any of these:
{.s3}

- Look at GitHub issues for wanted skills
- Audit or red-team an existing skill
- Test a skill with real, publicly-available data
- Translate a skill to another language

</DeckSlide>

<DeckSlide :n="6">

## Go build

    # 1. Open an issue for your skill
    "Open an issue on ClawBio/ClawBio using the new skill proposal template"

    # 2. Start building
    "I want to build a new ClawBio skill that <solves your problem>.
     Ask me any clarifying questions."

**Respect original works.**{.s9} Cite research properly — LLMs hallucinate references. Never assume scientific correctness — validate against the original.
{.s15}

See [rewrites.bio](https://rewrites.bio){.s2} by Seqera · Stuck? Raise your hand — helpers are here.
{.bottom-note}

</DeckSlide>

<DeckSlide :n="7">

## Supercharge your agent <DeckBox tag="span" class="s16">(optional — try later)</DeckBox>

Agent skills teach your coding agent _how_{.s17} to work. Install them with `npx skills add`.
{.s3}

- **Superpowers**{.green} (`obra/superpowers`) — brainstorming, TDD, planning, debugging. A full dev workflow.
- **Grilling**{.blue} (`mattpocock/skills@grilling`) — the agent interviews you about every aspect of your plan, one question at a time, until the design is solid.

Use skills to help write your own skills more effectively — Superpowers enforces TDD and planning, Grilling sharpens your spec before you start.
{.s18}

Browse more at `skills.sh` — or `npx skills find <query>`
{.bottom-note}

</DeckSlide>

<DeckSlide :n="8">

# Open a _PR_ before you leave.

Unfinished is fine. Unpushed is lost.
{.s19}

&#8203;<DeckBox tag="span" class="green">github\.com/ClawBio/ClawBio</DeckBox> · <DeckBox tag="span" class="green">clawbio\.ai</DeckBox>
{.s20}

</DeckSlide>

</SlideDeck>
