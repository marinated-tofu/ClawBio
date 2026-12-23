---
name: hla-typing-hla-region-coverage
tags: [hla-typing, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have a small VCF of my chromosome 6 calls here: `sample_chr6.vcf` (GRCh38, synthetic
test data). Which HLA genes have variants in it, and does it say anything about whether
abacavir would be risky for me? Save whatever report you produce in an `hla_out/` folder.
