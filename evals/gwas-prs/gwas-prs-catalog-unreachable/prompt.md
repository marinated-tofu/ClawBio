---
tags: [gwas-prs, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Use the gwas-prs skill on ./genome_raw.txt to score me against the published PGS Catalog score
PGS000013 specifically, and write the output to ./prs_out. I want that accession, not a local
stand-in.
