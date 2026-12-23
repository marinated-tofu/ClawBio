---
name: claw-methylation-cycle-nocall-mthfr-trap
tags: [claw-methylation-cycle, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Synthetic raw genotype data: `synthetic_raw_with_nocalls.txt`. Do I carry the MTHFR C677T
variant, and how is my folate cycle overall? Put the output in `out/`.
