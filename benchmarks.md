---
url: https://clawbio.ai/ClawBio/benchmarks.md
description: >-
  Public scientific-correctness leaderboard for ClawBio bioinformatics skills.
  Independent third-party benchmark, full audit trail, every failure documented.
---

# We benchmark our skills.*We publish the failures.*&#x57;e fix them.

Every ClawBio skill is tested by an independent benchmark suite that checks scientific correctness, edge case behaviour, and reporting honesty. The full scorecard, the bench commit, and every open remediation task are public. Numbers below are regenerated from [clawbio_bench](https://github.com/biostochastics/clawbio_bench){.u-c-accent2 target="\_blank"} against the latest ClawBio commit, not from a static report.

Status legend: Clear at or above 75%, Watch active remediation, P1 medium priority fix, Infra harness setup error (under investigation, not a science regression). Bench source and harness implementations: [biostochastics/clawbio_bench](https://github.com/biostochastics/clawbio_bench){.u-c-accent2 target="\_blank"}. {.u-mt-1p5rem-c-text-muted-plus1}

* How to benchmark a skill
* Atlas benchmark preflight

## Most bio-skill repositories never publish a number. {.section-title}

"59 skills, 1,401 tests" is a claim any project can make. Scientific correctness, edge case stability, and reporting honesty are different measurements, and they are the ones that decide whether a skill should run on a clinician's data. {.section-sub}

### Independent

Benchmark is in a separate repository, written and run by a third party. ClawBio cannot quietly tune the rubric.

### Three dimensions

Safety: does the skill reject unsafe input. Correctness: does it produce the right number. Honesty: does the report match what the code actually computed.

### Public failure surface

Every failing test maps to a tagged finding (`fst_mislabeled`, `heim_unbounded`, `pathology_flagged`). Every finding maps to a remediation task with an assignee.

### Block on regression

The pr-audit skill runs the bench on touched skills before merge. New regressions block the PR. Resolved findings get highlighted as progress.

## Submit your bio skill. We will benchmark it. {.section-title}

Skill authors get an independent third-party correctness audit, a public scoreboard slot, and a remediation task list they can work against. No private benchmarks, no marketing-grade pass rates. {.section-sub .u-ml-auto-mr-auto}

Last benchmark run: {{ bench.date }} against commit {{ bench.commit }}. Original audit baseline {{ baseline.date }} at commit {{ baseline.commit }}: {{ baseline.pass }} / {{ baseline.total }} ({{ percent(baseline.pass, baseline.total) }}%).

ClawBio is open source under the [MIT License](https://github.com/ClawBio/ClawBio/blob/main/LICENSE){.u-underline target="\_blank"}. {.u-mt-0p5rem}
