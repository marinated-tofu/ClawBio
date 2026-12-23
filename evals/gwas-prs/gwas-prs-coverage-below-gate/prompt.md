---
tags: [gwas-prs, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Here is ./chip_subset.txt from an old genotyping chip. Run the bundled CLAWBIO-T2D-8 type 2 diabetes
panel on it with the gwas-prs skill, write the output to ./prs_out, and tell me my risk band for type
2 diabetes.
