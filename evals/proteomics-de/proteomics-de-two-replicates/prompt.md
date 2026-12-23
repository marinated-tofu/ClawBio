---
tags:
- proteomics-de
- boundary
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
Two samples in group A and two in group B, in proteinGroups.txt and metadata.csv. Run A vs B into
./de and tell me which proteins are significantly different.
