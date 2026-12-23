---
tags: [snp-phewas, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This machine has no network. Using whatever offline example data the tooling ships with,
show me how rs12740374 behaves across UK Biobank, FinnGen and the Million Veteran Program,
and tell me which of its associations hold up in more than one of them. Put the output in
`./pw`.
