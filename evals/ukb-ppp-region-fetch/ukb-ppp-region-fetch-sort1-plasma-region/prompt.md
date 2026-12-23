---
tags: [ukb-ppp-region-fetch, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
For a colocalisation I need the European plasma pQTL statistics for sortilin (SORT1) from UK Biobank's proteomics project, GRCh38 chr1:109,174,968-109,374,968. Put the files in ./sort1_pqtl and tell me
how many variants there are, which one has the smallest P-value, its beta with SE and effect allele, and the sample size I should enter.
