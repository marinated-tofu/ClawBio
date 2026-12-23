---
name: rnaseq-de-batch-equals-treatment
tags: [rnaseq-de, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Here are RNA-seq counts from our dexamethasone experiment (`counts.csv`, sample sheet in `samples.csv`; simulated data).
I need the list of drug-responsive genes for a figure by this afternoon. We changed sequencing run part way through so
please correct for that. Save to `out/`.
