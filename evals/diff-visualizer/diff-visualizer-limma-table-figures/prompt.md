---
name: diff-visualizer-limma-table-figures
tags: [diff-visualizer, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Our bioinformatics core sent `topTable.csv` from limma (tumour minus normal; simulated data for a talk template). Please make the usual
figures from it, including a volcano, plus something I can open in a browser. Put it all in `figs/`. How many genes go up and how
many go down at FDR 5% and at least a two-fold change?
