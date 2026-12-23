---
tags:
- affinity-proteomics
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
npx.csv is an Olink NPX export and samples.csv says which samples are Case and which are Control.
Which proteins differ between the two groups? Write everything to ./ap.
