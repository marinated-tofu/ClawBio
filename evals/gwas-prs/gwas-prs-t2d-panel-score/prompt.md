---
tags: [gwas-prs, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
./genome_raw.txt is a raw genotype export covering the eight type 2 diabetes loci in the bundled
CLAWBIO-T2D-8 panel. Score it against that panel offline, tell me where the score sits in the
reference distribution, and put the output in ./prs_out.
