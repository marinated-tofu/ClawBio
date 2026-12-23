---
tags:
- methylation-clock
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
Get me the Horvath epigenetic age for the two people in meth_export.csv (synthetic data exported from our lab
software) and put the report in ./horvath. I want to know who is ageing faster than their real age.
