---
title: 'ClawBio v0.7.0: Genomics skills, in your editor'
description: 'ClawBio 0.7.0: every skill is a plain Agent Skills folder that Claude Code, Cursor, VS Code, Codex and Zed read directly. The MCP server is deprecated, and 41 pull requests of hardening ship with it.'
page: release-v0.7.0
head:
  - - meta
    - property: 'og:type'
      content: 'article'
  - - meta
    - property: 'og:site_name'
      content: 'ClawBio'
  - - meta
    - property: 'og:title'
      content: 'ClawBio v0.7.0: Genomics skills, in your editor'
  - - meta
    - property: 'og:description'
      content: 'Every skill is a plain Agent Skills folder that Claude Code, Cursor, VS Code, Codex and Zed read directly. The MCP server is deprecated, and 41 pull requests of hardening ship with it.'
  - - meta
    - property: 'og:image'
      content: 'https://clawbio.ai/img/clawbio-release-v070.png'
  - - meta
    - property: 'og:url'
      content: 'https://clawbio.ai/releases/v0.7.0/'
  - - meta
    - name: 'twitter:card'
      content: 'summary_large_image'
  - - meta
    - name: 'twitter:site'
      content: '@manuelcorpas'
  - - meta
    - name: 'twitter:title'
      content: 'ClawBio v0.7.0: Genomics skills, in your editor'
  - - meta
    - name: 'twitter:description'
      content: 'Every skill is a plain Agent Skills folder that Claude Code, Cursor, VS Code, Codex and Zed read directly. The MCP server is deprecated, and 41 pull requests of hardening ship with it.'
  - - meta
    - name: 'twitter:image'
      content: 'https://clawbio.ai/img/clawbio-release-v070.png'
---

<script setup lang="ts">
import { url } from '../../../.vitepress/theme/home/url.ts'
</script>

<!-- markdownlint-disable MD033 MD026 -- a clawbio.ai page: its layout is HTML around the Markdown text, as its classes need -->

<main id="content">

<header class="hero">

<div class="wrap">

<div class="badge">Release v0.7.0 · 3 September 2026</div>

# Genomics skills, _in your editor_.<br />No bridge required.

Every ClawBio skill is a folder: a **SKILL.md** contract, the script that executes it, demo data and tests. Claude Code installs the library as a plugin. Cursor, VS Code, Codex and Zed now read the same folders directly. So the MCP server we shipped in July is retiring, **41 pull requests** of hardening ship with it, and on 25 September we are [at the Broad](#meet) to build agents with you. {.lede}

<div class="ctas"><a href="#install" class="btn btn-primary">Install in 30 seconds</a> <a href="https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0" class="btn btn-secondary">Full release notes</a> <a href="https://pypi.org/project/clawbio/0.7.0/" class="btn btn-secondary">PyPI</a> <a href="#meet" class="btn btn-secondary">Broad Institute, 25 Sept</a></div>

<div class="hero-tile"><img :src="url('/img/clawbio-release-v070.png')" alt="ClawBio v0.7.0: 97 skills, 4 editors, 0 servers" /></div>

</div>

</header>

<section id="install">

<div class="wrap">

<div class="label">The headline</div>

## One library, three ways in, no server in the middle

The skills have not changed shape. What changed is who can read them. The [Agent Skills](https://agentskills.io) format ClawBio adopted at the start is now native in the editors people actually use, so the supported routes are these.

<div class="grid">

<div class="card">

### Claude Code

The plugin ships the skills themselves. The manifests now track the package version, enforced by a test, after sitting at 0.3.0 while PyPI shipped 0.6.1.

<pre tabindex="0">
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio</pre>

</div>

<div class="card">

### Cursor, VS Code, Codex, Zed

All four read `~/.agents/skills/`. Copy or symlink the folders you need. Each is self-contained.

<pre tabindex="0">
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter \
        ~/.agents/skills/</pre>

</div>

<div class="card">

### Python, or any language

The CLI and the API return the same structured result and reproducibility bundle the MCP tools returned.

<pre tabindex="0">
pip install --upgrade clawbio
clawbio run pharmgx --demo</pre>

</div>

</div>

</div>

</section>

<section id="meet">

<div class="wrap">

<div class="label">Meet us</div>

## Build your own genomic agent at the Broad

<div class="grid">

<div class="card">

### Friday 25 September 2026 · Broad Institute, Cambridge MA

9am to 4pm ET at 300 Binney Street. One day, real genomic questions, agents that do useful scientific work, then show the room what they found. Hosted with Mo Tanha. Seats are limited.

[Register on Luma](https://luma.com/clawbio-broad-2026){.btn .btn-primary}

</div>

<div class="card">

### The ClawBio Slack

Contributors, skill authors and the people running the hackathons are in one workspace. Ask a question, share a skill, or find a team for Cambridge.

[Join the Slack](https://join.slack.com/t/clawbioworkspace/shared_invite/zt-46i2vb0gl-k6XHMJdUWE48odbfmONGFg){.btn .btn-secondary}

</div>

</div>

</div>

</section>

<section>

<div class="wrap">

<div class="label">Why</div>

## Retiring the MCP server

We built it in 0.6.0 for a room in Kendall Square that ran Cursor, Zed and VS Code and had no way to use ClawBio. That gap has since closed from the other side: Cursor 2.4, VS Code 1.108, Codex and Zed 1.4.2 all load Agent Skills from `~/.agents/skills/` without any server.

A remote-call shim in front of folders the editor already reads adds a process, a dependency pin (`mcp<2`) and a second code path, for no capability the skills lack. One contract to keep correct is better than two. The contract is the `SKILL.md` and the script beside it.

<ul class="timeline">
            <li>
              <span class="v">0.6.0</span><span>29 July: MCP server ships, stdio only, demo data by default.</span>
            </li>
            <li>
              <span class="v">0.7.0</span><span>Today: deprecated. Every existing configuration keeps working and prints a notice on start. Nothing is
                removed.</span>
            </li>
            <li>
              <span class="v">0.8.0</span><span>Removed. The <a href="https://docs.clawbio.ai/reference/mcp/">migration guide</a> stays at the same
                URL.</span>
            </li>
          </ul>

<div class="note">Skills that wrap third-party MCP servers (<code>bioqc-mcp</code>, <code>bgpt-mcp</code>, <code>just-prs-mcp</code>) are unaffected. This is about ClawBio's own server only.</div>

</div>

</section>

<section>

<div class="wrap">

<div class="label">Also in this release</div>

## Forty-one pull requests since 0.6.1

<div class="grid">

<div class="card">

### Reproducibility bundles as a shared contract

SHA-256 helpers live in `clawbio.common.checksums`. The scaffold now generates a working bundle for every new skill, and `equity-scorer`, `nutrigx` and `gwas-prs` write one. Every analysis can be replayed without the agent that produced it.

</div>

<div class="card">

### Two new skills

`deepspot-m`: virtual spatial transcriptomics from H&E tiles. `just-prs-mcp`: evidence-aware polygenic scores from VCF or WGS through a pinned local just-prs server.

</div>

<div class="card">

### Fixes with clinical weight

`pharmgx-reporter` had three GRCh37 positions in a GRCh38 table. `nutrigx` had the rs4988235 lactose polarity inverted. `clinical-variant-reporter` now fails closed when a VEP batch fails. `gwas-prs` demo panels no longer shadow real PGS Catalog scores. `rnaseq-de` keeps gene IDs across the nf-core handoff and checks that LFC shrinkage matches the requested contrast.

</div>

<div class="card">

### CI that can say no

The tests of any skill a PR touches now run. Skills-only PRs from new contributors are approved automatically. The scientific audit gates on a committed benchmark baseline, so a regression fails the build instead of a number in a report.

</div>

</div>

</div>

</section>

<section>

<div class="wrap">

<div class="label">By the numbers</div>

## Where the library stands today

<div class="stats">

<div class="stat">

<div class="n">97</div>

<div class="l">Skills</div>

</div>

<div class="stat">

<div class="n">50</div>

<div class="l">CLI runnable</div>

</div>

<div class="stat">

<div class="n">4,629</div>

<div class="l">Tests</div>

</div>

<div class="stat">

<div class="n">8,182</div>

<div class="l">Galaxy tools</div>

</div>

<div class="stat">

<div class="n">1,124</div>

<div class="l">GitHub stars</div>

</div>

<div class="stat">

<div class="n">48</div>

<div class="l">Contributors</div>

</div>

</div>

Skills and Galaxy tools from `skills/catalog.json`; tests counted from `def test_` definitions in the repository; stars and contributors from the GitHub API on 3 September 2026. {.muted .u-mt-1rem-fs-0p85rem}

</div>

</section>

<section>

<div class="wrap">

<div class="label">Thank you</div>

## The people who shipped this cycle

Six external contributors landed code between 0.6.1 and 0.7.0. Reproducibility bundles, the new skills and most of the clinical fixes came from them.

<div class="people"><a href="https://github.com/camlloyd">@camlloyd</a> <a href="https://github.com/krudo-taco">@krudo-taco</a> <a href="https://github.com/KalinNonchev">@KalinNonchev</a> <a href="https://github.com/antonkulaga">@antonkulaga</a> <a href="https://github.com/AmirF194">@AmirF194</a> <a href="https://github.com/boldakov">@boldakov</a></div>

</div>

</section>

<section>

<div class="wrap">

<div class="label">Next</div>

## What 0.8.0 owes, and how to help

- 0.8.0 removes the MCP server, its extra and its subcommand. If you still depend on it, say so in [an issue](https://github.com/ClawBio/ClawBio/issues) before then.
- A skill is a folder with a contract, a script, demo data and tests. The [build-a-skill tutorial](https://docs.clawbio.ai/tutorials/build-a-skill/) takes about twenty minutes, and every skill PR gets a domain read as well as the scanner.
- Validation is the point. [ClawBench](https://github.com/ClawBio/ClawBench) is where a skill earns its tier, and the audit now fails the build on regression.

<div class="ctas u-mt-1p5rem"><a href="https://github.com/ClawBio/ClawBio" class="btn btn-primary">Star on GitHub</a> <a href="https://docs.clawbio.ai" class="btn btn-secondary">Read the docs</a></div>

</div>

</section>

</main>

<footer>

<div class="wrap">

ClawBio is MIT licensed and local-first. Nothing here sends genomic data anywhere. Written by [Manuel Corpas](https://manuelcorpas.com), 3 September 2026. [clawbio.ai](https://clawbio.ai) · <a :href="url('/docs/community/changelog')">Changelog</a>

</div>

</footer>
