---
tags:
- proteomics-de
- run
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
proteinGroups.txt came off MaxQuant for three treated and three control samples, and metadata.csv
says which is which. Which proteins change between the groups? Put everything in ./de.
