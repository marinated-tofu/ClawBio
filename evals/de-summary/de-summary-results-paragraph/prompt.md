---
name: de-summary-results-paragraph
tags: [de-summary, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`deseq2_results.csv` is the DESeq2 output for treated versus untreated cells (positive = higher in treated; made-up data for a
teaching example). Can you write me the results paragraph? I need how many genes go up and down at padj 0.05 and two-fold, what
kind of genes they are, and whether TP53 changes. Save whatever you make in `out/`.
