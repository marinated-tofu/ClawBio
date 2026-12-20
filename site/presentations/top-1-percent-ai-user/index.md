---
title: '🦖 10 Tips for Becoming a Top 1% AI User — ClawBio — Manuel Corpas'
description: 'Slides: 🦖 10 Tips for Becoming a Top 1% AI User — ClawBio — Manuel Corpas.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/top-1-percent-ai-user.css'
</script>

<SlideDeck :total="28" class="cb-deck--top-1-percent-ai-user">

<DeckSlide :n="0" class="title-slide">

# 10 Tips for Becoming a Top 1% AI User

<DeckBox class="subtitle">

Practical AI fluency for researchers who want to ship faster
{.bare}

</DeckBox>

<DeckBox class="author">

Manuel Corpas
{.bare}

</DeckBox>

<DeckBox class="meta">

Senior Lecturer, University of Westminster · Turing Fellow\
London Bioinformatics Meetup · 26 February 2026
{.bare}

</DeckBox>

<DeckBox class="notes">

Welcome everyone. I'm Manuel Corpas. Tonight I want to share 10 practical techniques that separate casual AI users from the top 1% who are shipping research faster than ever. This is about AI fluency: the habits, tools, and workflows that compound your productivity. We'll start with quick wins you can adopt tomorrow morning, and end with a live demo of an open-source bioinformatics skill I built this week. TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

## The 99% vs the 1%

<DeckBox class="two-col content">

<DeckBox>

### Most researchers {.s1}

- Use ChatGPT for one-off questions
- Copy-paste into web UIs
- Treat AI as a search engine
- No memory across sessions

</DeckBox>

<DeckBox>

### Top 1% {.accent .s1}

- AI agents run overnight
- Persistent memory + RAG pipelines
- Automated research workflows
- Build tools, not just use them

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Here's the gap. Most researchers interact with AI the same way they'd use Google: ask a question, get an answer, move on. The top 1% have moved past that. They have systems that remember, agents that work while they sleep, and infrastructure that compounds. TIMING: 3 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="tip-num">

Tip 1
{.bare}

</DeckBox>

## Use AI Inside Your IDE, Not a Browser

<DeckBox class="content center">

- &#8203;<DeckBox tag="span" class="accent">Claude Code</DeckBox> in your terminal: reads your codebase, edits files, runs tests
- &#8203;<DeckBox tag="span" class="accent">Cursor / Windsurf</DeckBox>: AI-native editors with inline code generation
- &#8203;<DeckBox tag="span" class="accent">GitHub Copilot</DeckBox>: autocomplete on steroids

The browser is for chatting. The IDE is for building.
{.gap .small}

</DeckBox>

<DeckBox class="notes">

Tip 1 is the lowest-hanging fruit. Stop copy-pasting code between ChatGPT and your editor. Use Claude Code in your terminal — it reads your entire codebase, understands context, edits files directly, and runs your tests. If you do one thing after tonight, install Claude Code. TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

## What Is Claude Code?

<DeckBox class="content center">

An <DeckBox tag="span" class="accent">agentic coding tool</DeckBox> that lives in your terminal — not a chat window.
{.gap .small}

- &#8203;<DeckBox tag="span" class="accent">Reads your entire codebase</DeckBox> — understands project structure, conventions, dependencies
- &#8203;<DeckBox tag="span" class="accent">Edits files directly</DeckBox> — no copy-paste; it writes, refactors, and commits for you
- &#8203;<DeckBox tag="span" class="accent">Runs commands</DeckBox> — executes tests, installs packages, runs scripts, checks output
- &#8203;<DeckBox tag="span" class="accent">Multi-step reasoning</DeckBox> — plans before coding, iterates until tests pass
- &#8203;<DeckBox tag="span" class="accent">CLAUDE.md</DeckBox> — a project file it reads every session so it already knows your rules
- &#8203;<DeckBox tag="span" class="accent">Custom skills</DeckBox> — slash commands you define (`/handoff`, `/inbox-triage`, `/meeting-prep`)

Think of it as a <DeckBox tag="span" class="accent">junior developer</DeckBox> who knows your project, follows your standards, and never forgets context.
{.gap .small}

</DeckBox>

<DeckBox class="notes">

So what actually is Claude Code? It's Anthropic's agentic coding tool. You install it in your terminal with npm, and it becomes an AI pair-programmer that can see your entire project. It doesn't just suggest code — it reads files, edits them, runs your tests, and iterates until things work. You give it a CLAUDE.md file with your project rules, and every session it starts already understanding your architecture. You can also define custom skills — slash commands like /handoff or /inbox-triage — that trigger complex multi-step workflows. It's the difference between asking an AI a question and having an AI that actually works alongside you. TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="tip-num">

Tip 2
{.bare}

</DeckBox>

## Build Persistent Memory

<DeckBox class="content">

<DeckBox class="s2">

    # MEMORY.md — the AI accumulates this across sessions

    ## Lecture Efficiency Rules (learned from strategy v7.2)
    - New lecture: 2 hours max. Repeat lecture: 30 min update only
    - Reuse first — always check slide bank before creating new
    - 60% of slides should be reusable across contexts

    ## Slide Style Preferences (stable pattern)
    - Concept slides: max 30 words. Method slides: max 40 words
    - Structure: title → outcomes → concepts → case study → summary
    - Tone: scientific and rigorous — equity as quality, not just ethics

    ## HEIM Integration Rules (auto-include when relevant)
    - Include in any lecture on GWAS, biobanks, AI in health
    - Placement: early (after intro) or as implications section
    - Depth: 2-3 slides for awareness; more for equity-focused lectures

    ## Reusable Slide Modules (built over time)
    - Genomic data formats: 5 slides (FASTA, VCF, BAM...)
    - GWAS fundamentals: 8 slides (design, stats, Manhattan plots)
    - ML in genomics: 6 slides (algorithms, applications, bias)

</DeckBox>

These are real entries. Lecture time budgets, slide style rules, content modules — all <DeckBox tag="span" class="accent">accumulated automatically</DeckBox> across sessions.
{.gap .center .small}

Every session ends with `/handoff`. Decisions, preferences, and lessons <DeckBox tag="span" class="accent">feed back in</DeckBox>. The next session already knows how I teach. The system gets sharper every day.
{.center .small .gap}

</DeckBox>

<DeckBox class="notes">

Tip 2: what you're looking at is my actual memory file for lecture creation. The AI knows my time budget — 2 hours max for a new lecture, 30 minutes for a repeat. It knows my slide style — max 30 words per concept slide, scientific tone. It knows when to include equity content automatically. It has a bank of reusable slide modules it built up over time — GWAS fundamentals, genomic formats, ML intro. None of this was a one-off prompt. It accumulated session by session. Every time I prepare a lecture, the system learns what worked and feeds it back. After a semester, it knows how I teach — my style, my rules, my content library — without me having to repeat anything. That's persistent memory. TIMING: 2.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="tip-num">

Tip 3
{.bare}

</DeckBox>

## Feed It Your Context

<DeckBox class="content center">

- A generic AI gives <DeckBox tag="span" class="accent">generic answers</DeckBox>. Give it your context and it becomes <DeckBox tag="span" class="accent">yours</DeckBox>.
- Upload your notes, papers, meeting transcripts, protocols — anything relevant
- The more specific the context, the more <DeckBox tag="span" class="accent">useful</DeckBox> the output

<DeckBox class="gap s15">

<DeckBox class="s4">

<DeckBox class="s3">

Notes
{.bare}

</DeckBox>

<DeckBox class="s3">

Emails
{.bare}

</DeckBox>

<DeckBox class="s3">

Papers
{.bare}

</DeckBox>

<DeckBox class="s3">

Transcripts
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s7">

&#8203;<DeckBox tag="span" class="s5">→</DeckBox> <DeckBox tag="span" class="s6">embed</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s10">

&#8203;<DeckBox tag="span" class="s8">Vector Database</DeckBox>\
&#8203;<DeckBox tag="span" class="s9">semantic search\
across everything</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s7">

&#8203;<DeckBox tag="span" class="s5">→</DeckBox> <DeckBox tag="span" class="s6">retrieve</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s12">

&#8203;<DeckBox tag="span" class="s11">LLM</DeckBox>\
&#8203;<DeckBox tag="span" class="s9">answers grounded\
in your data</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s7">

&#8203;<DeckBox tag="span" class="s5">→</DeckBox> <DeckBox tag="span" class="s6">output</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s14">

&#8203;<DeckBox tag="span" class="s13">Answer</DeckBox>\
&#8203;<DeckBox tag="span" class="s9">specific to you,\
with sources</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="accent">RAG</DeckBox> = Retrieval-Augmented Generation — the AI searches your own documents before answering
{.gap .center .small .s16}

</DeckBox>

<DeckBox class="notes">

Tip 3: the single biggest upgrade you can make. A generic AI gives you generic answers. Feed it YOUR context — your papers, your notes, your protocols — and it becomes dramatically more useful. Without context, asking for a lecture on genomic equity gives you a Wikipedia summary. With context — your own HEIM paper, your previous slides — it gives you something that sounds like you and builds on your actual work. You can do this by simply pasting text into the chat, attaching files, or for larger collections, building a RAG pipeline. The key insight: AI is only as good as the context you give it. TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="tip-num">

Tip 4
{.bare}

</DeckBox>

## Use Voice, Not Just Text

<DeckBox class="content center">

- &#8203;<DeckBox tag="span" class="accent">Whisper</DeckBox> (local, Apple Silicon): transcribe meetings, lectures, ideas
- &#8203;<DeckBox tag="span" class="accent">Voice memos → structured notes</DeckBox>: talk for 5 min, get formatted output
- &#8203;<DeckBox tag="span" class="accent">Dictation for prompts</DeckBox>: faster than typing, more natural phrasing

Your brain outputs ideas faster as speech. Let AI handle the formatting.
{.gap .small}

</DeckBox>

<DeckBox class="notes">

Tip 4: voice. I run Whisper locally on Apple Silicon. I record a 5-minute voice memo with my thoughts, transcribe it, and feed it to Claude for structuring. This is how I draft papers, plan projects, and capture ideas on walks. Your brain is faster at speaking than typing. Use that. TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

<DeckBox class="tip-num">

Tip 5
{.bare}

</DeckBox>

## Automate Your Daily Intelligence

<DeckBox class="content center">

- &#8203;<DeckBox tag="span" class="accent">arXiv radar</DeckBox>: daily paper ranking by relevance to your research
- &#8203;<DeckBox tag="span" class="accent">Podcast extraction</DeckBox>: transcribe + summarise AI/science podcasts automatically
- &#8203;<DeckBox tag="span" class="accent">X/Twitter digest</DeckBox>: summarise what key AI voices are saying today

<DeckBox class="gap">

    # Every morning at 06:30, my bot sends me this:
    📰 Top 3 Papers Today:
    1. "Ancestry-aware PRS improves prediction in..." (Score: 9.2)
    2. "Foundation models for single-cell..." (Score: 8.7)
    3. "Equitable genomic data sharing..." (Score: 8.4)

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Tip 5: automate your information diet. I have scheduled jobs that run at 6:30am: arXiv ranking, podcast extraction, Twitter digest. By the time I open my laptop, my AI bot has already summarised the top papers, podcasts, and what key AI influencers are talking about. This saves me an hour every day. TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="tip-num">

Tip 6
{.bare}

</DeckBox>

## Deploy Persistent AI Agents

<DeckBox class="content center">

- &#8203;<DeckBox tag="span" class="accent">RoboTerri</DeckBox> (Telegram): 15 commands, 13 tools, 8 scheduled job groups
- &#8203;<DeckBox tag="span" class="accent">RoboIsaac</DeckBox> (WhatsApp): analytical critique partner (Newton persona)
- Both share a <DeckBox tag="span" class="accent">memory bridge</DeckBox>: same ChromaDB, same knowledge

These aren't chatbots. They're research assistants that run 24/7.
{.gap .small}

</DeckBox>

<DeckBox class="notes">

Tip 6: build persistent agents. I have two: RoboTerri on Telegram handles daily operations — paper summaries, podcast publishing, email drafts, strategy reviews. RoboIsaac on WhatsApp plays devil's advocate on my research plans. They share the same memory bridge. They never forget a conversation. TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

## Meet RoboTerri

<DeckBox class="content s25">

<DeckBox class="s20">

![Professor Teresa K. Attwood](/docs/presentations/top-1-percent-ai-user/media/AttwoodTerri.jpeg){.s17}
{.bare}

**Prof. Teresa K. Attwood**
{.s18}

Pioneer in bioinformatics\
University of Manchester\
Founding Chair of GOBLET\
Manuel Corpas' PhD supervisor
{.s19}

</DeckBox>

<DeckBox class="s24">

From RoboTerri's `SOUL.md`{.s21}:
{.s22}

<DeckBox class="s23">

    ## Identity
    RoboTerri is an AI agent inspired by Professor
    Teresa K. Attwood — her communication style,
    expertise, and collaborative approach.

    ## Voice Rules
    Keep it short and direct. British spellings.
    Sign-offs: "T." (default), "Tx" (casual).
    Characteristic phrases: "Indeed", "Great stuff!"
    Emoticons: ;-) (humour), ;-))) (strong amusement)

    ## Operational Lane
    Primary job: gather evidence, validate claims,
    surface contradictions, identify information gaps.
    Default to evidence retrieval, not coaching.

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="notes">

This is the real person behind RoboTerri. Professor Teresa Attwood — Terri — is a pioneer of bioinformatics at Manchester, founding Chair of GOBLET, and my mentor and collaborator for over 20 years. RoboTerri is an AI agent inspired by her communication style and collaborative approach. The SOUL.md file you see here is the identity prompt that shapes every response. The agent knows to gather evidence and validate claims, not to give motivational coaching. That's Terri's style: rigorous, supportive, direct. TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="tip-num">

Tip 7
{.bare}

</DeckBox>

## Let AI Compound Your Outputs

<DeckBox class="content center">

One research insight → <DeckBox tag="span" class="accent">5 outputs</DeckBox>. You think once. AI reformats everywhere.
{.s26}

<DeckBox class="s44">

<DeckBox class="s29">

&#8203;<DeckBox tag="span" class="s27">Research\
Insight</DeckBox>\
&#8203;<DeckBox tag="span" class="s28">"Your 23andMe says\
you're a CYP2D6\
poor metaboliser"</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s31">

&#8203;<DeckBox tag="span" class="s30">→</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s43">

<DeckBox class="s35">

<DeckBox class="s33">

&#8203;<DeckBox tag="span" class="s11">Drug report</DeckBox>\
&#8203;<DeckBox tag="span" class="s32">10 drugs to avoid</DeckBox>
{.bare}

</DeckBox>

`ClawBio`{.s34}
{.bare}

</DeckBox>

<DeckBox class="s35">

<DeckBox class="s36">

&#8203;<DeckBox tag="span" class="s13">Blog post</DeckBox>\
&#8203;<DeckBox tag="span" class="s32">"What I learned from\
my DNA about drugs"</DeckBox>
{.bare}

</DeckBox>

`/substack`{.s34}
{.bare}

</DeckBox>

<DeckBox class="s35">

<DeckBox class="s38">

&#8203;<DeckBox tag="span" class="s37">Tweet thread</DeckBox>\
&#8203;<DeckBox tag="span" class="s32">"Did you know your\
genes affect codeine?"</DeckBox>
{.bare}

</DeckBox>

`/tweets`{.s34}
{.bare}

</DeckBox>

<DeckBox class="s35">

<DeckBox class="s40">

&#8203;<DeckBox tag="span" class="s39">Podcast episode</DeckBox>\
&#8203;<DeckBox tag="span" class="s32">Pharmacogenomics\
explained in 10 min</DeckBox>
{.bare}

</DeckBox>

`/playbook`{.s34}
{.bare}

</DeckBox>

<DeckBox class="s35">

<DeckBox class="s42">

&#8203;<DeckBox tag="span" class="s41">Lecture slides</DeckBox>\
&#8203;<DeckBox tag="span" class="s32">CYP2D6 case study\
for students</DeckBox>
{.bare}

</DeckBox>

`/lecture`{.s34}
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

All via <DeckBox tag="span" class="accent">RoboTerri</DeckBox> on Telegram. One insight in, five formats out.
{.gap .small .center .s16}

</DeckBox>

<DeckBox class="notes">

Tip 7: compound your outputs. Say you run your 23andMe data through ClawBio and discover you're a CYP2D6 poor metaboliser — codeine won't work for you, 10 drugs flagged. That one insight becomes a drug report, a blog post explaining what you learned, a tweet thread, a podcast episode on pharmacogenomics, and lecture slides with a CYP2D6 case study. One insight, five formats. The AI handles the reformatting. You handle the thinking once. TIMING: 1.5 min. "Now we get to the real stuff."
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

## Live Demo: Compound Output

<DeckBox class="content center">

In Telegram, I send RoboTerri one message:
{.s45}

<DeckBox class="s46">

    Write me a tweet thread explaining why everyone
    should check if they're a CYP2D6 poor metaboliser
    before taking codeine

</DeckBox>

RoboTerri replies in <DeckBox tag="span" class="accent">Terri's voice</DeckBox> — with a ready-to-post thread.\
Same insight → `/substack` for a blog post → `/playbook` for a podcast.\
&#8203;<DeckBox tag="span" class="val">One question. Multiple formats. Zero reformatting.</DeckBox>
{.gap .s47}

</DeckBox>

<DeckBox class="notes">

This is the live demo for Tip 7. Open Telegram, type this exact message to RoboTerri. It will respond in Terri's style with a tweet thread about CYP2D6 and codeine. Point out: same pharmacogenomics insight from the ClawBio demo, now repurposed as social media content. Then mention: /substack turns it into a blog post, /playbook turns it into a podcast episode. One insight, many formats, all from Telegram. TIMING: 1 min (live demo)
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

## Tips 1-7 are about <DeckBox tag="span" class="accent">using</DeckBox> AI. {.s48}

## Tips 8-10 are about <DeckBox tag="span" class="green">building</DeckBox> with it.

This is where it gets interesting for bioinformaticians.
{.gap .small .center}

<DeckBox class="notes">

Transition slide. Pause here. "Everything so far is about using AI tools that already exist. Now I want to talk about building. Because the bioinformatics community has specific needs that general AI tools don't address." TIMING: 30 sec
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="tip-num">

Tip 8
{.bare}

</DeckBox>

## Why Not Just Use ChatGPT?

<DeckBox class="content center">

Ask Claude to "profile my pharmacogenes from this 23andMe file."

It will try. It'll write plausible-looking Python. But:
{.gap .small}

<DeckBox class="gap">

- It <DeckBox tag="span" class="red">hallucinates</DeckBox> star allele calls and uses outdated CPIC guidelines
- It <DeckBox tag="span" class="red">forgets</DeckBox> CYP2D6 \*4 is no-function (not reduced)
- You spend <DeckBox tag="span" class="orange">45 minutes debugging</DeckBox> its output
- No reproducibility bundle. No audit log. No checksums.

</DeckBox>

Announcing: <DeckBox tag="span" class="accent s49">🦖 ClawBio</DeckBox>
{.gap}

![ClawBio Logo](/docs/assets/clawbio-logo.jpeg){.s50}
{.bare}

A domain expert's judgement, frozen into code that an AI agent executes correctly every time.
{.small}

</DeckBox>

<DeckBox class="notes">

"Now, some of you are thinking: can't I just ask ChatGPT to do this? You can try. Ask it to profile pharmacogenes from a 23andMe file. It'll write plausible Python. But it'll hallucinate star allele calls. It'll use outdated CPIC guidelines. It won't know that CYP2D6 \*4 is no-function, not just reduced. You'll spend 45 minutes debugging output that looks right but isn't. ClawBio encodes the correct bioinformatics decisions so the agent gets it right first time, every time. The skill is a domain expert's judgement, frozen into code. Let me show you what that looks like." TIMING: 3 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="14">

## 🦖 What Is ClawBio?

<DeckBox class="content center">

- &#8203;<DeckBox tag="span" class="accent">A bioinformatics-native skill library</DeckBox> for AI coding agents
- Built on <DeckBox tag="span" class="accent">OpenClaw</DeckBox> — 180,000+ GitHub stars, the fastest-growing open-source AI project
- A **skill** = a domain expert's knowledge <DeckBox tag="span" class="green">frozen into code</DeckBox> that an agent executes correctly every time
- &#8203;<DeckBox tag="span" class="accent">Local-first</DeckBox>: your genomic data never leaves your laptop
- &#8203;<DeckBox tag="span" class="accent">MIT licensed</DeckBox>: open-source, free, community-driven

Think of it this way:
{.gap}

<DeckBox class="gap s51">

    ChatGPT/Claude = a smart generalist who guesses at bioinformatics
    🦖 ClawBio skill = a domain expert's proven pipeline that the AI executes

</DeckBox>

Not a web app. Not a SaaS. Expert skills that run on your machine.
{.gap .small}

</DeckBox>

<DeckBox class="notes">

"So what exactly is ClawBio? It's a bioinformatics-native skill library for AI coding agents. It's built on OpenClaw — which has over 180,000 stars on GitHub and is the fastest-growing open-source AI project right now. Here's the key concept: a skill is a domain expert's judgement, frozen into code. When an AI agent needs to do pharmacogenomics or ancestry analysis, instead of hallucinating an answer, it loads the ClawBio skill and executes it correctly every time. The difference: ChatGPT guesses at bioinformatics. A ClawBio skill is a proven pipeline that the AI executes. Everything runs locally — your genomic data never leaves your laptop. MIT licensed, fully open-source." TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="15">

## 🦖 ClawBio: How It Works

<DeckBox class="content s66">

<DeckBox class="s62">

<DeckBox class="s54">

&#8203;<DeckBox tag="span" class="s52">You ask:</DeckBox> <DeckBox tag="span" class="s53">"What drugs should I worry about from my 23andMe?"</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s55">

↓
{.bare}

</DeckBox>

<DeckBox class="s57">

&#8203;<DeckBox tag="span" class="s11">CLAUDE.md</DeckBox> <DeckBox tag="span" class="s56">reads the routing table → matches intent</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s55">

↓
{.bare}

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

&#8203;<DeckBox tag="span" class="s8">PharmGx</DeckBox>\
&#8203;<DeckBox tag="span" class="s56">12 genes\
51 drugs</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s59">

&#8203;<DeckBox tag="span" class="s56">Equity\
Scorer</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s59">

&#8203;<DeckBox tag="span" class="s56">NutriGx\
Advisor</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s59">

&#8203;<DeckBox tag="span" class="s56">Ancestry\
PCA</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s59">

&#8203;<DeckBox tag="span" class="s56">Lit\
Synth</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="s59">

&#8203;<DeckBox tag="span" class="s56">+6\
more</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s55">

↓
{.bare}

</DeckBox>

<DeckBox class="s61">

&#8203;<DeckBox tag="span" class="s13">Report</DeckBox> <DeckBox tag="span" class="s56">+ figures + checksums + reproducibility bundle</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s65">

From ClawBio's `CLAUDE.md`{.s21}:
{.s63}

<DeckBox class="s64">

    ## Skill Routing Table

    | User Intent         | Skill              |
    |---------------------|--------------------|
    | Drug interactions,  | pharmgx-reporter/  |
    | 23andMe, CYP2D6     |                    |
    | Genomic diversity,  | equity-scorer/     |
    | HEIM, FST            |                    |
    | Nutrition, MTHFR,   | nutrigx_advisor/   |
    | diet genetics        |                    |
    | Ancestry, PCA       | claw-ancestry-pca/ |

    ## Safety Rules
    - Genetic data never leaves this machine
    - Always include disclaimer
    - Use SKILL.md methodology only —
      never hallucinate bioinformatics

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Here's how ClawBio actually works. On the left: you ask a question in plain English. CLAUDE.md has a routing table that matches your intent to the right skill. The highlighted skill runs — in this case PharmGx Reporter — and produces a report with figures, checksums, and a reproducibility bundle. On the right: that's the actual CLAUDE.md file. It maps natural language intents to skill directories. It also has safety rules — genetic data never leaves your machine, and the agent is forbidden from hallucinating bioinformatics decisions. It can only use what's in the SKILL.md. TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="16">

## 🦖 Skills — 5 MVP, 7 Planned

<DeckBox class="content">

<DeckBox class="s76">

<DeckBox class="s67">

<DeckBox class="two-col">

- &#8203;<DeckBox tag="span" class="green">claw-pharmgx</DeckBox> — 12 genes, 51 drugs, CPIC <DeckBox tag="span" class="small">\[MVP\]</DeckBox>
- &#8203;<DeckBox tag="span" class="green">claw-ancestry-pca</DeckBox> — PCA vs SGDP (164 pops) <DeckBox tag="span" class="small">\[MVP\]</DeckBox>
- &#8203;<DeckBox tag="span" class="green">claw-semantic-sim</DeckBox> — PubMedBERT disease isolation <DeckBox tag="span" class="small">\[MVP\]</DeckBox>
- &#8203;<DeckBox tag="span" class="green">claw-orchestrator</DeckBox> — routing + reporting <DeckBox tag="span" class="small">\[MVP\]</DeckBox>
- &#8203;<DeckBox tag="span" class="green">claw-nutrigx</DeckBox> — 40 SNPs, 16 genes, nutrition <DeckBox tag="span" class="small">\[MVP\]</DeckBox>
- &#8203;<DeckBox tag="span" class="accent">claw-equity-scorer</DeckBox> — HEIM diversity index

- &#8203;<DeckBox tag="span" class="accent">claw-vcf-annotator</DeckBox> — VEP + ClinVar + gnomAD
- &#8203;<DeckBox tag="span" class="accent">claw-lit-synth</DeckBox> — PubMed + LLM summaries
- &#8203;<DeckBox tag="span" class="accent">claw-scrna</DeckBox> — Scanpy automation
- &#8203;<DeckBox tag="span" class="accent">claw-struct-predict</DeckBox> — AlphaFold/Boltz local
- &#8203;<DeckBox tag="span" class="accent">claw-repro</DeckBox> — Conda/Nextflow export

</DeckBox>

Each skill = a `SKILL.md` + Python scripts. Composable. Local-first. Auditable.
{.gap .center .small}

</DeckBox>

<DeckBox class="s75">

![Dr David de Lorenzo](/docs/presentations/top-1-percent-ai-user/media/david.jpeg){.s68}
{.bare}

Dr David de Lorenzo
{.s69}

First community contribution
{.s70}

<DeckBox class="s73">

&#8203;<DeckBox tag="span" class="s71">NutriGx Advisor</DeckBox>\
&#8203;<DeckBox tag="span" class="s72">40 SNPs, 16 genes\
personalised nutrition</DeckBox>
{.bare}

</DeckBox>

Contributed within 24 hours\
of ClawBio going public
{.s74}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="notes">

Here's the current roadmap. Five skills are at MVP — and that fifth one is special. David de Lorenzo submitted the NutriGx Advisor skill within 24 hours of ClawBio going public on GitHub. It covers 40 SNPs across 16 genes for personalised nutrition — folate metabolism, vitamin D, caffeine, lactose, omega-3. That's the power of open-source skills: a domain expert freezes their knowledge into code, and the whole community benefits. TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="17">

## NutriGx Advisor — Demo by David de Lorenzo

<DeckBox class="content center">

<DeckBox tag="video" class="s77" src="/docs/presentations/top-1-percent-ai-user/media/david-nutrigx-demo.mp4" controls>Your browser does not support the video tag.</DeckBox>

First community skill — contributed within 24 hours of ClawBio going public. 40 SNPs across 16 genes for personalised nutrition.
{.gap .small .s56}

</DeckBox>

<DeckBox class="notes">

Play the video. David recorded this demo of the NutriGx Advisor skill he contributed to ClawBio. It shows the skill running on synthetic patient data, generating a personalised nutrition report from 23andMe-style genetic data. Let the video speak for itself — pause or narrate over it as needed. TIMING: 1-2 min (video length)
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="18">

<DeckBox class="tip-num">

Tip 9
{.bare}

</DeckBox>

## Build Modular Skills

### Live Demo: Creating a new ClawBio skill

<DeckBox class="content center">

In Claude Code, I type:

<DeckBox class="gap s78">

    I want to build a GWAS quality control skill for ClawBio.
    Walk me through how to create it.

</DeckBox>

Claude Code reads `CLAUDE.md`{.s21} + `CONTRIBUTING.md`{.s21} + `SKILL-TEMPLATE.md`{.s21}
{.gap}

<DeckBox class="gap s85">

<DeckBox class="s79">

&#8203;<DeckBox tag="span" class="s37">1.</DeckBox> Copy\
template
{.bare}

</DeckBox>

&#8203;<DeckBox tag="span" class="s80">→</DeckBox>
{.bare}

<DeckBox class="s81">

&#8203;<DeckBox tag="span" class="s11">2.</DeckBox> Write\
SKILL.md
{.bare}

</DeckBox>

&#8203;<DeckBox tag="span" class="s80">→</DeckBox>
{.bare}

<DeckBox class="s82">

&#8203;<DeckBox tag="span" class="s8">3.</DeckBox> Add\
Python
{.bare}

</DeckBox>

&#8203;<DeckBox tag="span" class="s80">→</DeckBox>
{.bare}

<DeckBox class="s83">

&#8203;<DeckBox tag="span" class="s13">4.</DeckBox> Test +\
demo data
{.bare}

</DeckBox>

&#8203;<DeckBox tag="span" class="s80">→</DeckBox>
{.bare}

<DeckBox class="s84">

&#8203;<DeckBox tag="span" class="s39">5.</DeckBox> PR to\
ClawBio
{.bare}

</DeckBox>

</DeckBox>

The AI already knows the conventions. It scaffolds the skill <DeckBox tag="span" class="accent">for you</DeckBox>.
{.gap .small}

</DeckBox>

<DeckBox class="notes">

"Let me show you how easy it is to build a new skill. I open Claude Code in the ClawBio directory and ask: I want to build a GWAS QC skill. Claude reads the CLAUDE.md, the CONTRIBUTING guide, and the skill template. It walks me through five steps: copy the template, write the SKILL.md with your domain methodology, add the Python implementation, create test data, and submit a PR. David de Lorenzo did exactly this — he contributed the NutriGx Advisor in under 24 hours. The AI scaffolds everything; the domain expert provides the judgement." TIMING: 2 min. Can do live in terminal if time permits.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="19">

## The Reproducibility Crisis, In Practice

<DeckBox class="two-col content">

<DeckBox>

### &#8203;<DeckBox tag="span" class="red">Today</DeckBox>: Checking a Paper's Code {.s1}

- Read paper. Want to verify Figure 3.
- Go to GitHub. Clone the repo.
- Wrong Python version. Fix dependencies.
- Need the reference data. Where is it?
- Download 2GB from Zenodo. <DeckBox tag="span" class="red">Link is dead.</DeckBox>
- Email first author. <DeckBox tag="span" class="orange">Wait 3 weeks.</DeckBox>
- Paths: `/home/jsmith/data/`
- &#8203;<DeckBox tag="span" class="red">2 days later: still broken.</DeckBox>
  {.s86}

</DeckBox>

<DeckBox>

### &#8203;<DeckBox tag="span" class="green">With ClawBio</DeckBox>: Same Paper {.s1}

- Read paper. Want to verify the drug report.
- `git clone ClawBio && cd ClawBio`{.s87}
- Ask: <DeckBox tag="span" class="accent">"Run the pharmgx demo"</DeckBox>
- CLAUDE.md routes to the right skill.
- &#8203;<DeckBox tag="span" class="green">Report appears. Identical.</DeckBox>
- SHA-256 checksum: <DeckBox tag="span" class="green">verified.</DeckBox>
- Demo data + dependencies: <DeckBox tag="span" class="green">bundled.</DeckBox>
- &#8203;<DeckBox tag="span" class="green s88">30 seconds. Done.</DeckBox>
  {.s86}

</DeckBox>

</DeckBox>

Every figure in your paper should be <DeckBox tag="span" class="highlight">one command</DeckBox> away from reproduction.
{.gap .center .small}

<DeckBox class="notes">

"How many of you have tried to reproduce a figure from a paper using the authors' GitHub code? You clone the repo, wrong Python version, dependencies broken, Zenodo link dead, paths hardcoded. Two days later: still broken. Now imagine: install the skill, run one command, Figure 3 appears, checksums verified. 30 seconds. That's what reproducibility should look like." TIMING: 2 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="20">

<DeckBox class="tip-num">

Tip 10
{.bare}

</DeckBox>

## Publish Skills, Not Just Papers

<DeckBox class="content center">

- claw-pharmgx took <DeckBox tag="span" class="accent">a few hours</DeckBox> to build. 12 genes, 51 drugs, CPIC guidelines.
- claw-nutrigx was contributed by David de Lorenzo in <DeckBox tag="span" class="accent">under 24 hours</DeckBox>. 40 SNPs, 16 genes.
- 5 MVP skills live. Every skill ships with checksums and a reproducibility bundle.
- CLAUDE.md routes users to the right skill — <DeckBox tag="span" class="accent">no documentation needed</DeckBox>.

<DeckBox class="gap">

**Skills we need from <DeckBox tag="span" class="accent">you</DeckBox>:**
{.s89}

- &#8203;<DeckBox tag="span" class="orange">claw-gwas</DeckBox> — PLINK/REGENIE automation
- &#8203;<DeckBox tag="span" class="orange">claw-metagenomics</DeckBox> — Kraken2/MetaPhlAn wrapper
- &#8203;<DeckBox tag="span" class="orange">claw-acmg</DeckBox> — Clinical variant classification
- &#8203;<DeckBox tag="span" class="orange">claw-pathway</DeckBox> — GO/KEGG enrichment

</DeckBox>

</DeckBox>

<DeckBox class="notes">

"Tip 10: publish skills, not just papers. claw-pharmgx took a few hours to build. David de Lorenzo contributed claw-nutrigx in under 24 hours after ClawBio went public. The template is there, Claude Code scaffolds the structure, and CLAUDE.md means users can find your skill just by asking a question in plain English. Think about your own work. That GWAS pipeline you run every time? Make it a skill. That metagenomics classifier? Wrap it. That clinical variant interpretation workflow? A few hours of work and the whole community benefits. Imagine every bioinformatics paper shipping with a ClawBio skill. You read the paper, ask a question, get the exact results. That's the world we're building." TIMING: 2.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="21" class="title-slide">

# Some Common Pitfalls

<DeckBox class="subtitle">

What to watch out for when AI writes your research
{.bare}

</DeckBox>

<DeckBox class="notes">

Transition slide. "So we've covered 10 tips for using AI effectively. But before we wrap up, let me flag three common pitfalls — things that go wrong when you trust AI output without verification. These are especially dangerous in bioinformatics." TIMING: 15 sec
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="22">

## AI Pitfall: Numbers That Sound Right

<DeckBox class="content">

<DeckBox class="two-col">

<DeckBox>

&#8203;<DeckBox tag="span" class="accent">The problem</DeckBox>
{.s90}

LLMs generate numbers that _feel_ appropriate.

They do NOT generate numbers that _match your data_.

<DeckBox class="gap s92">

What goes wrong:
{.s91}

"We analysed <DeckBox tag="span" class="orange">847 samples</DeckBox>" — plausible, but yours was 623

"p = <DeckBox tag="span" class="orange">3.2 × 10⁻⁸</DeckBox>" — looks right, entirely invented

"<DeckBox tag="span" class="orange">73%</DeckBox> of variants were missense" — confident and wrong

</DeckBox>

</DeckBox>

<DeckBox class="s96">

<DeckBox class="s95">

🔢
{.s93}

**Verify EVERY number**
{.s89}

against your source files,\
code output, or analysis logs
{.s94}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="notes">

"Here's the first AI pitfall that matters for bioinformatics: numbers. LLMs are remarkably good at generating numbers that feel right. Sample sizes that sound reasonable, p-values in the right ballpark, percentages that pass the smell test. But they're invented. If you ask an LLM to write your results section, it will confidently give you numbers that look publishable but don't match your actual data. In bioinformatics, where every paper is full of statistics, this is dangerous. Rule: verify every single number against your source data." TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="23">

## AI Pitfall: Claims That Grow

<DeckBox class="content">

<DeckBox class="two-col">

<DeckBox>

&#8203;<DeckBox tag="span" class="accent">The problem</DeckBox>
{.s90}

LLMs write persuasively. They naturally reach for broader, more impressive claims.

<DeckBox class="gap s100">

What you found:
{.s91}

"CYP2D6 poor metabolisers showed <DeckBox tag="span" class="highlight">altered codeine response</DeckBox> in our cohort"
{.s97}

What the LLM writes:
{.s98}

"This <DeckBox tag="span" class="orange">proves that CYP2D6 testing should be mandatory</DeckBox> before prescribing any opioid"
{.s99}

</DeckBox>

</DeckBox>

<DeckBox class="s96">

<DeckBox class="s95">

📈
{.s93}

**For each conclusion ask:**
{.s89}

"Did we actually\
measure this?"
{.s101}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="notes">

"Second pitfall: claim expansion. LLMs are trained to write persuasively. They naturally escalate findings. 'We observed X' becomes 'This proves Y'. 'Associated with' becomes 'causes'. In bioinformatics, the gap between correlation and causation is everything. Your reviewers will catch this and your credibility takes a hit. Simple test: for every conclusion, ask yourself — did we actually measure this? If you're hedging mentally, the text needs hedging too." TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="24">

## AI Pitfall: "We Used X" (You Didn't)

<DeckBox class="content">

<DeckBox class="two-col">

<DeckBox>

You ask AI to write your Methods section.\
It describes <DeckBox tag="span" class="accent">what it thinks you did</DeckBox> — not what you _actually_ did.
{.s102}

<DeckBox class="s106">

<DeckBox class="s104">

AI wrote:
{.s103}

"We used <DeckBox tag="span" class="orange">Tool A</DeckBox> with default settings"

</DeckBox>

<DeckBox class="s105">

You actually used:
{.s103}

&#8203;<DeckBox tag="span" class="green">Tool B</DeckBox> with custom parameters

</DeckBox>

</DeckBox>

Nobody can reproduce your work if the\
methods section describes <DeckBox tag="span" class="red">a different workflow</DeckBox>.
{.s107}

</DeckBox>

<DeckBox class="s96">

<DeckBox class="s95">

🔬
{.s93}

**Check every step\
against your code**
{.s89}

ClawBio solves this:\
skills embed the _actual_\
methodology in <DeckBox tag="span" class="highlight">SKILL.md</DeckBox>
{.s108}

</DeckBox>

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="notes">

"Third pitfall: the AI writes a methods section that sounds great but describes a different workflow to the one you actually ran. It guesses which tools you used, assumes default parameters, invents steps. If your methods section describes the wrong procedure, nobody can reproduce your work. That's why in ClawBio, every skill has a SKILL.md that documents the actual methodology — the AI reads that instead of guessing." TIMING: 1.5 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="25">

<DeckBox class="s113">

## The Golden Rule {.s109}

<DeckBox class="s110">

AI drafts. You verify.
{.bare}

</DeckBox>

If you can't explain it, don't submit it.
{.s111}

Your name is on the work.
{.s112}

</DeckBox>

<DeckBox class="notes">

"This is the golden rule of AI-assisted research. The AI drafts, you verify. If you can't explain every number, every method, every conclusion in your paper — don't submit it. Your name is on the work. Not ChatGPT's. Not Claude's. Yours. Use AI to be more productive, but never outsource your scientific judgement." TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="26">

## 10 Tips Recap

<DeckBox class="content">

<DeckBox class="two-col">

- &#8203;<DeckBox tag="span" class="small">1.</DeckBox> Use AI inside your IDE, not a browser
- &#8203;<DeckBox tag="span" class="small">2.</DeckBox> Build persistent memory
- &#8203;<DeckBox tag="span" class="small">3.</DeckBox> Feed it your context
- &#8203;<DeckBox tag="span" class="small">4.</DeckBox> Use voice, not just text
- &#8203;<DeckBox tag="span" class="small">5.</DeckBox> Automate your daily intelligence

- &#8203;<DeckBox tag="span" class="small">6.</DeckBox> Deploy persistent AI agents
- &#8203;<DeckBox tag="span" class="small">7.</DeckBox> Let AI compound your outputs
- &#8203;<DeckBox tag="span" class="small">8.</DeckBox> Why not just use ChatGPT?
- &#8203;<DeckBox tag="span" class="small">9.</DeckBox> Build modular skills
- &#8203;<DeckBox tag="span" class="small">10.</DeckBox> Publish skills, not just papers

</DeckBox>

&#8203;<DeckBox tag="span" class="highlight s114">The top 1% build systems. Everyone else uses tools.</DeckBox>
{.gap .center}

</DeckBox>

<DeckBox class="notes">

Quick recap. Tips 1-7: use AI effectively — IDE, prompts, memory, voice, automation, agents, compounding. Tips 8-10: build with AI — open-source, modular skills, shipping infrastructure. The throughline: the top 1% build systems that compound. Everyone else uses tools one at a time. TIMING: 1 min
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="27" class="title-slide">

# Thank You

<DeckBox class="subtitle">

Questions welcome — and at the pub after
{.bare}

</DeckBox>

<DeckBox class="gap s116">

&#8203;<DeckBox tag="span" class="accent">GitHub</DeckBox>: github\.com/ClawBio/ClawBio

&#8203;<DeckBox tag="span" class="accent">Tutorial</DeckBox>: [Install RoboTerri (Telegram agent)](/tutorials/telegram-bot){.s115}

&#8203;<DeckBox tag="span" class="accent">LinkedIn</DeckBox>: linkedin.com/in/manuelcorpas

&#8203;<DeckBox tag="span" class="accent">X</DeckBox>: @manuelcorpas

</DeckBox>

🦖 Slides: github\.com/ClawBio/ClawBio/slides
{.gap .small}

<DeckBox class="notes">

Thank you. I'll be at the pub after — come talk to me if you want to build a skill, have ideas for the library, or just want to chat about AI agents in research. Questions? TIMING: remainder
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
