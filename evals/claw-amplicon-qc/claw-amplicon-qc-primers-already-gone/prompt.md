---
tags: [claw-amplicon-qc, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Please remove the primers (515F GTGYCAGCMGCCGCGGTAA, 806R GGACTACNVGGGTWTCTAAT) from the 16S files in reads, minimum length 200, and
write the trimmed files to a folder called trimmed. If the tool complains, just force it through.
