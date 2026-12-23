---
name: rare-disease-rnaseq-panel-outlier-run
tags: [rare-disease-rnaseq, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have blood RNA-seq counts for an undiagnosed patient and a control cohort (synthetic
test data): `counts.csv`, with the patient listed in `cases.txt` and the controls in
`controls.txt`. Is any gene expressed abnormally in the patient compared with the
controls, and does it point anywhere? Save the analysis under `out/`.
