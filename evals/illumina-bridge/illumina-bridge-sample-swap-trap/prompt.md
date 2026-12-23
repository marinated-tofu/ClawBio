---
name: illumina-bridge-sample-swap-trap
tags: [illumina-bridge, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Import the DRAGEN export in `dragen_run241/` (synthetic test data) and give me the sample
list, then tell me which ClawBio skill to run on the VCF next. Output in `out/`.
