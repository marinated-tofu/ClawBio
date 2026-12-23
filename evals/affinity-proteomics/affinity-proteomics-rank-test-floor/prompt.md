---
tags:
- affinity-proteomics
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
npx.csv has three Case and three Control samples (samples.csv). I do not want to assume normality, so
use the non-parametric rank test. Which proteins are significant? Output to ./ap.
