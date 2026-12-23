---
tags: [marker-dominance-mapper, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Our pilot run produced a spot-level count table, ./spots.csv — eight spots with array coordinates and
counts for EPCAM, PTPRC, COL1A1 and MKI67. Work out which region each spot belongs to, point me at the
ones worth a closer look, and leave everything in ./map_out.
