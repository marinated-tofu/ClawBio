---
tags: [mendelian-randomisation, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
bp_cad.tsv has my 6 blood pressure instruments (independent, alleles matched) with the effect sizes from the blood pressure GWAS and from the coronary
disease GWAS. Can you run the MR and tell me the causal effect of blood pressure on coronary disease?
