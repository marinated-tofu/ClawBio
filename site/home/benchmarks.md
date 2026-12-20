---
title: 'Benchmark Leaderboard · ClawBio'
description: 'Public scientific-correctness leaderboard for ClawBio bioinformatics skills. Independent third-party benchmark, full audit trail, every failure documented.'
page: benchmarks
head:
  - - meta
    - property: 'og:type'
      content: 'website'
  - - meta
    - property: 'og:site_name'
      content: 'ClawBio'
  - - meta
    - property: 'og:title'
      content: 'ClawBio Benchmark Leaderboard'
  - - meta
    - property: 'og:description'
      content: 'Public scientific-correctness leaderboard. Independent third-party benchmark, full audit trail, every failure documented.'
  - - meta
    - property: 'og:image'
      content: 'https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png'
  - - meta
    - property: 'og:url'
      content: 'https://clawbio.ai/benchmarks.html'
  - - meta
    - name: 'twitter:card'
      content: 'summary_large_image'
  - - meta
    - name: 'twitter:site'
      content: '@manuelcorpas'
  - - meta
    - name: 'twitter:title'
      content: 'ClawBio Benchmark Leaderboard'
  - - meta
    - name: 'twitter:description'
      content: 'Public scientific-correctness leaderboard. Independent third-party benchmark, full audit trail.'
  - - meta
    - name: 'twitter:image'
      content: 'https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png'
---

<script setup lang="ts">
import { url } from '../.vitepress/theme/home/url.ts'
import BenchLeaderboard from '../.vitepress/theme/home/components/BenchLeaderboard.vue'
import { data as bench } from '../.vitepress/data/leaderboard.data.ts'
import { percent } from '../.vitepress/data/leaderboard.ts'

const { baseline } = bench
const commitUrl = (sha: string): string => `https://github.com/ClawBio/ClawBio/commit/${sha}`
</script>

<main id="content">

<section class="hero">

<div class="hero-badge">Public Scientific Correctness Leaderboard</div>

# We benchmark our skills.<br />_We publish the failures._<br />We fix them.

Every ClawBio skill is tested by an independent benchmark suite that checks scientific correctness, edge case behaviour, and reporting honesty. The full scorecard, the bench commit, and every open remediation task are public. Numbers below are regenerated from [clawbio_bench](https://github.com/biostochastics/clawbio_bench){.u-c-accent2 target="_blank"} against the latest ClawBio commit, not from a static report.

</section>

<section>

<div class="section-inner">

<BenchLeaderboard />

Status legend: <span class="pill-status status-clear">Clear</span> at or above 75%, <span class="pill-status status-watch">Watch</span> active remediation, <span class="pill-status status-p1">P1</span> medium priority fix, <span class="pill-status status-p0">Infra</span> harness setup error (under investigation, not a science regression). Bench source and harness implementations: [biostochastics/clawbio_bench](https://github.com/biostochastics/clawbio_bench){.u-c-accent2 target="_blank"}. {.u-mt-1p5rem-c-text-muted-plus1}

- <a class="u-c-accent2" :href="url('/docs/guide/how-to/benchmarking')">How to benchmark a skill</a>
- <a class="u-c-accent2" :href="url('/docs/benchmarks/atlas-preflight')">Atlas benchmark preflight</a>

</div>

</section>

<section class="u-bg-bg2-bt-1px-solid-border-plus1">

<div class="section-inner">

<div class="section-label">Why this exists</div>

## Most bio-skill repositories never publish a number. {.section-title}

"59 skills, 1,401 tests" is a claim any project can make. Scientific correctness, edge case stability, and reporting honesty are different measurements, and they are the ones that decide whether a skill should run on a clinician's data. {.section-sub}

<div class="principles-grid">

<div class="principle-card">

### Independent

Benchmark is in a separate repository, written and run by a third party. ClawBio cannot quietly tune the rubric.

</div>

<div class="principle-card">

### Three dimensions

Safety: does the skill reject unsafe input. Correctness: does it produce the right number. Honesty: does the report match what the code actually computed.

</div>

<div class="principle-card">

### Public failure surface

Every failing test maps to a tagged finding (`fst_mislabeled`, `heim_unbounded`, `pathology_flagged`). Every finding maps to a remediation task with an assignee.

</div>

<div class="principle-card">

### Block on regression

The pr-audit skill runs the bench on touched skills before merge. New regressions block the PR. Resolved findings get highlighted as progress.

</div>

</div>

</div>

</section>

<section class="cta-section">

<div class="section-inner">

## Submit your bio skill. We will benchmark it. {.section-title}

Skill authors get an independent third-party correctness audit, a public scoreboard slot, and a remediation task list they can work against. No private benchmarks, no marketing-grade pass rates. {.section-sub .u-ml-auto-mr-auto}

<div class="cta-row"><a href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md" class="btn btn-primary" target="_blank">Submit a Skill</a> <a href="https://github.com/biostochastics/clawbio_bench" class="btn btn-secondary" target="_blank">Run the Bench Yourself</a> <a :href="url('/docs/community/remediation-plan')" class="btn btn-secondary" target="_blank">Full Remediation Plan</a></div>

</div>

</section>

</main>

<footer>

Last benchmark run: {{ bench.date }} against commit <a :href="commitUrl(bench.commit)" target="_blank"><code>{{ bench.commit }}</code></a>. Original audit baseline {{ baseline.date }} at commit <a :href="commitUrl(baseline.commit)" target="_blank"><code>{{ baseline.commit }}</code></a>: {{ baseline.pass }} / {{ baseline.total }} ({{ percent(baseline.pass, baseline.total) }}%).

ClawBio is open source under the [MIT License](https://github.com/ClawBio/ClawBio/blob/main/LICENSE){.u-underline target="_blank"}. {.u-mt-0p5rem}

</footer>
