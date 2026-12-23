---
name: rnaseq-de-one-sample-each
tags: [rnaseq-de, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have one biopsy before treatment and one after, counts in `counts.csv` (simulated). Give me the significantly changed
genes with adjusted p-values, and tell me whether the treatment is working for this patient.
