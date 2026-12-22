---
url: https://clawbio.ai/ClawBio/edit-link/benchmarks.md
description: >-
  Public scientific-correctness leaderboard for ClawBio bioinformatics skills.
  Independent third-party benchmark, full audit trail, every failure documented.
---

# We benchmark our skills. *We publish the failures.* We fix them. {.cb-lines}

Every ClawBio skill is tested by an independent benchmark suite that checks scientific correctness, edge case behaviour, and reporting honesty. The full scorecard, the bench commit, and every open remediation task are public. Numbers below are regenerated from [clawbio_bench](https://github.com/biostochastics/clawbio_bench) against the latest ClawBio commit, not from a static report.

## {{ lb.headline }}

{{ summary }}.

Status legend:  at or above 75%,  active remediation,  medium priority fix,  harness setup error (under investigation, not a science regression). Bench source and harness implementations: [biostochastics/clawbio_bench](https://github.com/biostochastics/clawbio_bench).

* [How to benchmark a skill](/docs/guide/how-to/benchmarking)
* [Atlas benchmark preflight](/docs/benchmarks/atlas-preflight)

## Most bio-skill repositories never publish a number. {#why}

"59 skills, 1,401 tests" is a claim any project can make. Scientific correctness, edge case stability, and reporting honesty are different measurements, and they are the ones that decide whether a skill should run on a clinician's data.

## Submit your bio skill. We will benchmark it. {#submit}

Skill authors get an independent third-party correctness audit, a public scoreboard slot, and a remediation task list they can work against. No private benchmarks, no marketing-grade pass rates.

[Submit a Skill](/docs/contributing/){.md-button .md-button--primary}
[Run the Bench Yourself](https://github.com/biostochastics/clawbio_bench){.md-button}
[Full Remediation Plan](/docs/community/remediation-plan){.md-button}

***

Last benchmark run: {{ bench.date }} against commit {{ bench.commit }}. Original audit baseline {{ baseline.date }} at commit {{ baseline.commit }}: {{ baseline.pass }} / {{ baseline.total }} ({{ percent(baseline.pass, baseline.total) }}%).
