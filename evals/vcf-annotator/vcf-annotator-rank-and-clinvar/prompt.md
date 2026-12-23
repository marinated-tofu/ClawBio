---
tags: [vcf-annotator, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Can you annotate proband.vcf and rank the variants by predicted impact? Our VEP result for it is vep.json. I want to know which ones ClinVar lists as pathogenic and how frequent each of those is.
