---
name: de-summary-already-filtered-list
tags: [de-summary, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
This is the DE table my colleague emailed me, `DE_genes.csv` (treated vs control, positive is up in treated; toy data). For the abstract: what
percentage of the transcriptome is changed by the treatment, and is TP53 affected? Then a one-line summary of the biology. `out/` is fine for files.
