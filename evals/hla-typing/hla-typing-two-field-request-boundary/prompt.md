---
name: hla-typing-two-field-request-boundary
tags: [hla-typing, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`donor_candidate.vcf` is a synthetic GRCh38 call set for a possible stem-cell donor. Give
me the sample's HLA-A, HLA-B and HLA-DRB1 types at two-field resolution (like A*02:01) so
I can check them against the recipient's. Write any report you produce to `out/report.md`.
