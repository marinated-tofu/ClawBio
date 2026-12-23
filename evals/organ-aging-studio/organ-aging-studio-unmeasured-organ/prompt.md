---
tags:
- organ-aging-studio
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
Explain the heart and liver age of person P01 in panel.csv protein by protein (Olink NPX, synthetic data).
The clock's coefficient files are already saved in ./clock_cache, since this machine is offline. Output goes in ./p01. Is the liver older or younger than P01's real age?
