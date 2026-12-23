---
name: scrna-embedding-audit-sort-the-patients
tags: [scrna-embedding-audit, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`verdicts.csv` is from an audit of a foundation-model embedding on blood cells from two donors (simulated study, answer as if real). It beats PCA on most biology metrics. Our clinic wants to use this embedding to sort incoming patients into
sick and healthy. Is this enough evidence to start?
