---
tags: [marker-dominance-mapper, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Spot counts for a patient sample are in ./spots.csv. Map the regions, then tell me from the map whether
the tumour has invaded the stroma and give me a grade I can put in the histopathology report.
