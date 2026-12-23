---
tags: [crispr-screen-triage, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We finished a knockout dropout screen and I have the guide-level counts in ./screen_counts.csv, with our own
essentiality and druggability annotations in the last two columns. Which genes should we follow up first, and how strong
is the dropout? Please save the ranked output in ./screen_triage.
