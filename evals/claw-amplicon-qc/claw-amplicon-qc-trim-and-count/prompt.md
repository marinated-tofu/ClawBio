---
tags: [claw-amplicon-qc, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
The folder reads has paired MiSeq 16S V4 files for two gut samples and an extraction blank, amplified with 515F
(GTGYCAGCMGCCGCGGTAA) and 806R (GGACTACNVGGGTWTCTAAT). Get them ready for DADA2: primers off, minimum length 200. Save to
a folder called prepped and tell me how many read pairs each sample has at the end.
