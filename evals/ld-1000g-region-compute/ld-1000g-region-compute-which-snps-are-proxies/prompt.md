---
tags: [ld-1000g-region-compute, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
region.vcf.gz has phased genotypes for our reference samples around our lead SNP 3_71000000_G_T (GRCh38), and panel.tsv says which ancestry group each sample is in. Our GWAS was in
Europeans. Can I use any of these as a proxy for the lead, r2 above 0.8: 3_70980000_G_A, 3_70995000_C_T, 3_71001000_T_C, 3_71009000_A_G, 3_71018000_A_C? Put the results in ./ld.
