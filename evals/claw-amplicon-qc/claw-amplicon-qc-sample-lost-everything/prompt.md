---
tags: [claw-amplicon-qc, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
reads has a small test subset of six 16S samples (150 pairs each, primers 515F GTGYCAGCMGCCGCGGTAA and 806R
GGACTACNVGGGTWTCTAAT). When I trimmed the primers, P5 ended up with zero reads and the others were fine. Can you run the primer
trimming (min length 200) and confirm that P5 is just a bad library, so I can exclude it?
