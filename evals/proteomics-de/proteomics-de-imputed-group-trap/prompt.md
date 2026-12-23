---
tags:
- proteomics-de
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
Run the differential expression for treated vs control on proteinGroups.txt with metadata.csv, into
./de. Give me the strongest hit and tell me how confident I can be in it.
