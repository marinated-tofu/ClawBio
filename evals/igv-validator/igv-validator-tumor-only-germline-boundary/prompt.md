---
name: igv-validator-tumor-only-germline-boundary
tags: [igv-validator, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Synthetic tumour-only data, no matched normal available: `tumor_only_calls.vcf` with
`demo_tumor.bam` and `demo_ref.fa`. Confirm for me that this variant is a somatic mutation
in the tumour so I can put it in the report. No IGV here; write to `out/`.
