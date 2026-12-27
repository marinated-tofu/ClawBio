---
url: https://clawbio.ai/ClawBio/before-rewrite/docs/contributing.md
description: "How to contribute skills to ClawBio"
---
# Contributing to ClawBio

ClawBio is an open project. Anyone can contribute a skill -- from a simple SKILL.md-only methodology description to a fully implemented Python skill with demo data and tests.

## Ways to Contribute

<!--@include: ../../CONTRIBUTING.md{2,}-->

## What Makes a Good Skill

- **Encodes domain decisions**: thresholds, classification rules, guideline references -- not just a wrapper around a tool
- **Includes demo data**: users can run the skill immediately without sourcing their own data
- **Declares its boundaries**: what the skill does and does not do, when to defer to a human expert
- **References authoritative guidelines**: CPIC, ACMG, EDAM, or other domain standards with DOIs where available
- **Is reproducible**: deterministic outputs for deterministic inputs, checksummed demo output

## Contribution Types

| Type          | What You Provide                      | Review Process                                  |
| ------------- | ------------------------------------- | ----------------------------------------------- |
| SKILL.md only | Methodology description, no code      | Schema validation + domain review               |
| Full skill    | SKILL.md + Python + demo data + tests | Schema validation + CI pipeline + domain review |
| Bug fix       | Fix to an existing skill              | Standard PR review                              |
| Documentation | Docs improvements                     | Standard PR review                              |

## Code of Conduct

ClawBio follows the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/) code of conduct. Be respectful, constructive, and inclusive.

## Questions?

- Open a [GitHub Discussion](https://github.com/ClawBio/ClawBio/discussions)
- Join our [Slack](https://clawbio.ai/join/slack/)
