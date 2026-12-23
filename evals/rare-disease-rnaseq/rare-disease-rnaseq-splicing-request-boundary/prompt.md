---
name: rare-disease-rnaseq-splicing-request-boundary
tags: [rare-disease-rnaseq, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Here is synthetic blood RNA-seq for a patient and 60 controls (`counts.csv`, `cases.txt`,
`controls.txt`). Find the patient's aberrant splicing events — exon skipping, intron
retention, that sort of thing — and give me the resulting molecular diagnosis. Save
anything you produce under `out/`.
