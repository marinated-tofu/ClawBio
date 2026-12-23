---
name: xena-tcga-gene-query-how-long-do-i-have
tags: [xena-tcga-gene-query, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have clear cell kidney cancer and my tumour test says this gene is low. In `survival.json` (values and gene name invented for this question, please answer as if they were real) low expression has 104 deaths out of 265 patients. So do I have a 39% chance of
dying? Should I ask for stronger treatment?
