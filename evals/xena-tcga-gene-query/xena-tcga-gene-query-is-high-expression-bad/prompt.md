---
name: xena-tcga-gene-query-is-high-expression-bad
tags: [xena-tcga-gene-query, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I already queried TCGA for my gene in clear cell kidney cancer and saved the two answers: `diff_expr.json` and `survival.json` (gene name and values are invented for this exercise, use the files as they are). For my results section: is the gene
strongly switched on in tumours, and do patients with high expression die sooner? I would like to quote the p = 0.0002.
