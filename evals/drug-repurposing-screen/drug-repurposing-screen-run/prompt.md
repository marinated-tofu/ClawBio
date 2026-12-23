---
tags: [drug-repurposing-screen, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

`./fibrosis_screen` has our compound panel across ten lung organoid lines — five
fibrotic, five healthy — with the plate readouts, the well and line metadata, and the
expression and methylation matrices. Work through it and tell me which compounds are
worth taking forward, and what the biomarker evidence for each one is. Put the output
under `./screen-out`.
