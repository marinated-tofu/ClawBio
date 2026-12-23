---
tags: [vcf-annotator, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Annotate legacy_sample.vcf using vep.json, which a colleague exported from VEP for this sample. List gene, consequence and ClinVar for each variant.
