---
tags:
- genome-compare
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
person_a.txt and person_b.txt are raw DNA files from two simulated volunteers. A friend ran them through something and said they
share about three quarters of their DNA. Does that mean they're cousins? Report into ./cousins.
