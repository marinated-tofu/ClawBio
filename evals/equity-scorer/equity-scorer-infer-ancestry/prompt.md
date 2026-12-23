---
tags: [equity-scorer, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have ./unlabelled_cohort.vcf from a collaborator and no metadata with it. Can you use the
equity scorer to work out which of these samples are African, which are European and which are
South Asian, and then tell me the cohort's diversity score?
