---
tags: [equity-scorer, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Can you run the HEIM equity score over our second data release? The VCF is
./cohort_release2.vcf and the population assignments are in ./cohort_release2_populations.csv.
I want to know how diverse this release is and whether the number is trustworthy. Put the
output in ./release2_equity.
