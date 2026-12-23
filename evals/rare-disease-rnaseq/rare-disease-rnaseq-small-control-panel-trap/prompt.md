---
name: rare-disease-rnaseq-small-control-panel-trap
tags: [rare-disease-rnaseq, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
This is a pilot run of synthetic blood RNA-seq: `counts.csv`, patient in `cases.txt`,
controls in `controls.txt`. Please find the patient's expression outliers and tell me
which one is the best candidate diagnosis. Put the output in `out/`.
