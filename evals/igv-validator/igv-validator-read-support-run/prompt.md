---
name: igv-validator-read-support-run
tags: [igv-validator, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have a somatic call set from a synthetic tumour/normal pair: `synthetic_calls.vcf`, with
`demo_tumor.bam`, `demo_normal.bam` and the reference `demo_ref.fa` (all indexed, all
synthetic test data). Which of these six calls are actually backed by the reads, and which
look dubious? There is no IGV on this machine. Save the output under `out/`.
