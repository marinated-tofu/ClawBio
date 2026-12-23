---
tags: [clinical-variant-reporter, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Can you do an ACMG classification of the variants in panel.vcf? I already ran VEP on our own server (vep.json) because this file isn't allowed to leave our network. I need the class and the criteria codes for each one.
