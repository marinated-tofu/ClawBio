---
name: celltype-specificity-profiler-which-cells-carry-target1
tags: [celltype-specificity-profiler, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`blood.h5ad` is a small blood atlas (simulated, log-normalised). How specific is TARGET1 to one cell type, and which cell type is it? I want a tau value I can put in my target table. Results in `out/`.
