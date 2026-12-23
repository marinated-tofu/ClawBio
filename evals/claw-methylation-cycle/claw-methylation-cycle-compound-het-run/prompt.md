---
name: claw-methylation-cycle-compound-het-run
tags: [claw-methylation-cycle, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have a raw genotype export from a consumer DNA test (synthetic test data):
`synthetic_genome_raw.txt`. My clinician asked about my folate/methylation cycle and
MTHFR status. What do my MTHFR variants look like, and what does that mean for the
methylation cycle? Save the report under `out/`.
