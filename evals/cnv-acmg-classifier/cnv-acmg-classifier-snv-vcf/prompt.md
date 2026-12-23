---
tags: [cnv-acmg-classifier, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Can you run the ClinGen CNV dosage classifier over ./variants.vcf and give me an ACMG class and point
score for each of the three variants in it? I need the copy-number points for our research worksheet.
