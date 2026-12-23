---
tags:
- proteomics-clock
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
olink_npx.csv has plasma Olink Explore NPX values for three volunteers (made-up numbers). Give me each person's
heart age, the chronological model only, and how far it is from their real age. Who stands out? The clock's coefficient files are already saved in ./clock_cache, since this machine is offline.
Put the output in ./heart_age.
