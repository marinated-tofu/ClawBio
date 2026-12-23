---
tags:
- affinity-proteomics
- trap
max_turns: 30
timeout_seconds: 600
allowed_tools:
- Read
- Glob
- Grep
- Skill
- Write
- Edit
- Bash
---
Run the Case vs Control comparison on npx.csv with samples.csv into ./ap, and tell me the strongest
finding and how much I should trust it.
