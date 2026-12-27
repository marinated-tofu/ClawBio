---
url: https://clawbio.ai/ClawBio/before-rewrite/benchmarks.md
description: "Public scientific-correctness leaderboard for ClawBio bioinformatics skills. Independent third-party benchmark, full audit trail, every failure documented."
---
# _We benchmark our skills._ _We publish the failures._ _We fix them._

Skills are tested by an [independent benchmark suite](https://github.com/biostochastics/clawbio_bench) that checks scientific correctness, edge case behaviour, and reporting honesty.

## {{ lb.headline }}

{{ summary }}.

{{ bench.note }}

Status legend:  at or above 75%,  active remediation,  medium priority fix,  harness setup error (under investigation, not a science regression). Bench source and harness implementations: [biostochastics/clawbio_bench](https://github.com/biostochastics/clawbio_bench).

- [How to benchmark a skill](/docs/benchmarking)

##  Most bio-skill repositories never publish a number.

"59 skills, 1,401 tests" is a claim any project can make. Scientific correctness, edge case stability, and reporting honesty are different measurements, and they are the ones that decide whether a skill should run on a clinician's data.

- **Independent.** Benchmark is in a separate repository, written and run by a third party. ClawBio cannot quietly tune the rubric.
- **Three dimensions.** Safety: does the skill reject unsafe input. Correctness: does it produce the right number. Honesty: does the report match what the code actually computed.
- **Public failure surface.** Every failing test maps to a tagged finding (fst_mislabeled, heim_unbounded, pathology_flagged). Every finding maps to a remediation task with an assignee.
- **Block on regression.** The pr-audit skill runs the bench on touched skills before merge. New regressions block the PR. Resolved findings get highlighted as progress.

## Submit your bio skill. We will benchmark it.

Skill authors get an independent third-party correctness audit, a public scoreboard slot, and a remediation task list they can work against. No private benchmarks, no marketing-grade pass rates.

[Submit a Skill](/docs/contributing/)
[Run the Bench Yourself](https://github.com/biostochastics/clawbio_bench)
[Full Remediation Plan](https://github.com/ClawBio/ClawBio/blob/main/REMEDIATION-PLAN.md)

Last benchmark run: {{ bench.date }} against commit {{ bench.commit }}. Original audit baseline {{ baseline.date }} at commit {{ baseline.commit }}: {{ baseline.pass }} / {{ baseline.total }} ({{ percent(baseline.pass, baseline.total) }}%).
