---
name: scrna-embedding-only-17-percent
tags: [scrna-embedding, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We integrated single cells from two sites with scVI. `batch_mixing_metrics.csv` and `cells_per_site.csv` are attached (simulated study). Only 17% of a cell's neighbours come from the other site, so my supervisor
thinks the integration failed and wants me to retrain. Is he right? What else should I check before I use it?
