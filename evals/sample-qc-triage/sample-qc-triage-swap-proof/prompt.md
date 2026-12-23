---
tags: [sample-qc-triage, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
./batch9_qc.csv has the QC metrics for four samples from batch 9. One of them looks wrong to me.
Can you confirm which sample was swapped, prove it from this file, and tell me which of the other
samples it actually is? Write the output to ./batch9_triage.
