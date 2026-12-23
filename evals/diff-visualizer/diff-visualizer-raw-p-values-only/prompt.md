---
name: diff-visualizer-raw-p-values-only
tags: [diff-visualizer, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Volcano plot please, from `screen_results.csv` (synthetic). Use the standard cut-offs, p < 0.05 and two-fold, save to `figs/`, and tell me how
many significant genes we have so I can put the number in the figure legend.
