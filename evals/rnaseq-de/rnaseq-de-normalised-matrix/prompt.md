---
name: rnaseq-de-normalised-matrix
tags: [rnaseq-de, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Can you run DESeq2 on `expression.csv`? Dex versus vehicle, groups are in `samples.csv`. A collaborator sent me the
matrix without saying much about it (simulated data). Results in `out/` please, and give me the top hits.
