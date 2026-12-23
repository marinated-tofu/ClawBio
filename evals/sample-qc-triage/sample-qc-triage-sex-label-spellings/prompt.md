---
tags: [sample-qc-triage, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Please run the sample QC triage over ./plate12_qc.csv. The expected sexes came from our sample
sheet and the observed sexes came from the sex-check step of the pipeline, and I want to know
whether we have a sample mix-up on this plate. Put the output in ./plate12_triage.
