---
tags: [busco-assessor, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
The folder beetle_tx is the BUSCO output for our Trinity transcriptome of a beetle, run on the cluster. Can you write a short
completeness report into a folder called report and tell me: how many markers are missing, and does the duplication mean the assembly
went wrong and has to be redone?
