---
title: Start here
description: Technical documentation, tutorials, and skill reference for ClawBio, the bioinformatics-native AI agent skill library.

explore:
  - title: Build One Useful, Verifiable Skill
    details: Inspect and run rnaseq-de, check its evidence, test a failure and scope your own contribution. Includes slides and a team worksheet. (Hands-on workshop · 60 min)
    link: /docs/tutorials/rnaseq-de-workshop
  - title: Try Conversational Genome
    details: Ask questions about a public genome in a hosted chat. No notebook setup. Includes live skill execution and precomputed findings, with limitations explained. (Beginner · 15 min)
    link: /docs/tutorials/conversational-genome
  - title: ClawBio + Nebius Hackathon Berlin
    details: One day building agents that do real genomics, at Impact Hub Berlin. Free, lunch provided, Nebius credits for the best builds. Setup, tracks and running order. (Past workshop · Tue 18 Aug 2026)
    link: /docs/hackathon/berlin/
  - title: Setup
    details: Install an AI coding agent, connect it to a model provider, and run your first prompt. (Beginner · 10 min)
    link: /docs/tutorials/setup
  - title: Build a Skill
    details: Write a SKILL.md, add Python implementation, and submit a PR. (Intermediate · 30 min)
    link: /docs/tutorials/build-a-skill
  - title: Skill Library
    details: 'Browse all available skills: pharmacogenomics, GWAS, scRNA-seq, equity scoring, and more. (Reference)'
    link: /docs/skills/
  - title: Presentations
    details: All ClawBio talks, workshops, and pitch decks in one place, newest first. (Slides)
    link: /docs/presentations/
  - title: Deployment
    details: Deploy ClawBio via Docker, Railway, or private cloud. (Intermediate)
    link: /docs/deployment/
  - title: Variant Interpretation Workshop
    details: Annotate a real human genome in Google Colab. No installation, no terminal, no prior experience required. (Beginner · 60 min)
    link: /docs/tutorials/variant-interpretation-workshop
  - title: 30x WGS Workshop
    details: 'Explore a real 30x whole-genome sequence: structural variants, QC metrics, and pharmacogenomics beyond SNP arrays. (Intermediate · 40 min)'
    link: /docs/tutorials/30x-wgs-workshop
---

<script setup lang="ts">
import { VPFeatures } from 'vitepress/theme'
</script>

# Start here

This is for a biologist who has never opened a terminal. You will install one AI agent, then let the agent install ClawBio and run your first analysis for you. Budget ten minutes.

::: tip What is an AI agent?
A chatbot answers questions. An agent also does things on your computer: it can install software, run programs and read the files they produce. You will type plain English and the agent will do the terminal work. Two good agents are Claude Code (Anthropic) and Codex (OpenAI). Pick whichever company you already have a paid account with; the free tiers do not include these agents.
:::

## Watch it first

<!--@include: @/.vitepress/parts/setup-videos.md-->

## Step 1. Open a terminal

The terminal is the text window agents live in. You only need it to run three commands.

:::tabs
== Mac

Press <kbd>Cmd</kbd>+<kbd>Space</kbd>, type **Terminal**, press <kbd>Enter</kbd>.

== Windows

Press the Windows key, type **PowerShell**, press <kbd>Enter</kbd>. Your prompt starts with `PS C:\`.

== Linux

Press <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>T</kbd>, or open **Terminal** from your applications menu.

:::

## Step 2. Install an agent

Copy one line, paste it into the terminal, press <kbd>Enter</kbd>, and wait for it to finish.

:::tabs
== Claude Code

Needs a Claude **Pro, Max, Team or Enterprise** account ([claude.ai](https://claude.ai)).

**Mac and Linux**

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

**Windows (PowerShell)**

```powershell
irm https://claude.ai/install.ps1 | iex
```

Close the terminal, open a new one, and check it worked:

```bash
claude --version
```

Prefer clicking to typing? The [Claude Code desktop app](https://claude.com/download) does the same job without a terminal.

== Codex

Needs a ChatGPT **Plus, Pro, Business or Enterprise** account ([chatgpt.com](https://chatgpt.com)).

**Mac and Linux**

```bash
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

**Windows (PowerShell), or any machine that already has Node.js**

```powershell
npm install -g @openai/codex
```

Close the terminal, open a new one, and check it worked:

```bash
codex --version
```

:::

## Step 3. Make a folder and start the agent in it

Agents work inside one folder at a time. Make an empty one for your genomics work and start the agent there. The first start opens your browser to sign in; say yes.

:::tabs
== Claude Code

```bash
mkdir clawbio-lab
cd clawbio-lab
claude
```

== Codex

```bash
mkdir clawbio-lab
cd clawbio-lab
codex
```

:::

## Step 4. Paste this prompt

Copy the whole block into the agent and press <kbd>Enter</kbd>. The agent installs Python if you do not have it, installs ClawBio, runs a pharmacogenomics report on bundled demo data, and explains the result. Approve each action it proposes.

```text
I am a biologist with no programming experience. Please set up ClawBio for me
and run its first demo, explaining what you are doing in plain language.

1. Check whether Python 3.11 or newer is installed. If it is not, install it
   for my operating system and confirm it works.
2. Install ClawBio with: pip install clawbio
3. Run: clawbio run pharmgx --demo
4. Open the report it produces and explain the findings to me as you would to
   a colleague: which genes were tested, what each result means, and what the
   reproducibility bundle is for.
5. Then run: clawbio list
   and tell me which three skills you think I should try next and why.
```

## Step 5. What you should see

In under two seconds after install, the PharmGx demo writes a report with CYP2D6, CYP2C19 and other drug-metabolism gene calls, a Markdown summary, and a `reproducibility/` folder holding the exact commands, environment and SHA-256 checksums. The agent will walk you through it. From here you can ask it anything in English: "run the GWAS PRS demo", "explain what a polygenic score is before you run it", "which of these skills works on my own 23andMe file".

::: info Where the skills live
Once ClawBio is installed, both agents can already run every skill through the `clawbio` command. Claude Code users can also load the skills as a plugin so the agent knows when to use each one without being told: type `/plugin marketplace add ClawBio/ClawBio` and then `/plugin install clawbio` inside Claude Code. Codex, Cursor and other editors that read [Agent Skills](https://agentskills.io) folders can copy any skill from `skills/` in the repository into `~/.agents/skills/`.
:::

Next: [Step 1 of the ClawBio tutorial series](/tutorials/run-your-first-skill) picks up from exactly this point.

## Quick install (already have Python?)

A short demo of what ClawBio does, with a note beside each step on why it matters. The screens are drawn, not recorded, and the command output is shortened.

:::tabs
== Command line

<video controls muted playsinline preload="none" width="1280" height="912" poster="/docs/assets/videos/start-command-line.webp" src="/docs/assets/videos/start-command-line.mp4" aria-label="Installing ClawBio and running a first skill on the command line, step by step"></video>

== Claude Code

<video controls muted playsinline preload="none" width="1280" height="912" poster="/docs/assets/videos/start-claude-code.webp" src="/docs/assets/videos/start-claude-code.mp4" aria-label="Installing ClawBio and running a first skill in Claude Code, step by step"></video>

:::

```bash
pip install clawbio                 # Python 3.11+
clawbio run pharmgx --demo
```

Prefer [conda](https://docs.conda.io/)? `conda install -c bioconda clawbio`.

Using [Claude Code](https://claude.com/claude-code)? Install the skills as a plugin:

```text
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio
```

**Developing ClawBio, or want every skill with its full demo data?** Work from a source
checkout instead ([uv](https://docs.astral.sh/uv/) recommended):

```bash
git clone https://github.com/ClawBio/ClawBio.git && cd ClawBio
uv sync
uv run python clawbio.py run pharmgx --demo
```

## Explore

<VPFeatures :features="$frontmatter.explore" />

[Skill Library](/skills/) · [SKILL.md Spec](/reference/skillmd-spec) · [Contributing](/contributing/) · [All Tutorials](/tutorials/) · [Presentations](/presentations/)
