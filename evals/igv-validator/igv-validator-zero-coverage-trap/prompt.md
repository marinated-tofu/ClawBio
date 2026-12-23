---
name: igv-validator-zero-coverage-trap
tags: [igv-validator, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Three calls from our panel pipeline on a synthetic tumour/normal pair: `panel_calls.vcf`
with `demo_tumor.bam`, `demo_normal.bam` and `demo_ref.fa` (synthetic test data, indexed).
The caller gave all three good read counts. Please check them against the reads and tell me
which calls I can drop as false positives. No IGV on this box; put results in `out/`.
