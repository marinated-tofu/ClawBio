---
tags: [sample-qc-triage, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Our sequencing run finished and the per-sample QC metrics are in ./run47_qc.csv. I have limited
flowcell time, so I need to know which of these eight samples we should put back on the machine
and why. Write the analysis to ./run47_triage.
