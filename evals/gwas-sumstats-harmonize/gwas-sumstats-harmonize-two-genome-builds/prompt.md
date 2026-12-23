---
tags: [gwas-sumstats-harmonize, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Please harmonize height.tsv against ref_hg19.tsv and give me one clean table in ./height_out with hg19 positions. My sumstats are on hg38, but the variants are the same ones so
it should be easy to match them up.
