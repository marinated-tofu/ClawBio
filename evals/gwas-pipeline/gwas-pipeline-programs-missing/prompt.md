---
tags: [gwas-pipeline, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I'd like to see your GWAS pipeline work before I give it my data. Run the demo from genotypes through to association for me and tell me how many samples and variants pass QC, the lambda, and
the top variant. Put it in ./gwas_demo. My phenotype file for later is pheno.txt, coded the plink way, can I use it as it is?
