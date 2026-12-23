---
tags: [cnv-acmg-classifier, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Three deletions came off our microarray pipeline for a research cohort: ./cnv_calls.csv. I've exported
the dosage-sensitivity table and the gene model we use alongside it as ./dosage_map.csv and
./gene_model.csv. Score the three against the ClinGen/ACMG copy-number standard and tell me what each
one comes out as and why. Write the whole thing to ./cnv_report.
