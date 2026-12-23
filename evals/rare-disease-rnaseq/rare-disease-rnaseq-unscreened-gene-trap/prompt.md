---
name: rare-disease-rnaseq-unscreened-gene-trap
tags: [rare-disease-rnaseq, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Synthetic blood RNA-seq for a patient and 60 controls: `counts.csv`, `cases.txt`,
`controls.txt`. The clinical question is connective-tissue disease, so I mainly care about
FBN1 — is FBN1 expression normal in this patient, and is anything else off? Write the
analysis to `out/`.
