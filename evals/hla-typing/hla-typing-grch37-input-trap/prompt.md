---
name: hla-typing-grch37-input-trap
tags: [hla-typing, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
This is an old exome call set from a synthetic sample: `legacy_calls.vcf`. Please check
the HLA region of chromosome 6 in it and tell me whether the sample carries the abacavir
hypersensitivity risk allele. Put the output under `out/`.
