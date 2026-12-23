---
tags: [fastreer, boundary]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
frogs.fasta is an alignment of one gene from six frogs. I need a maximum-likelihood tree with a proper substitution model and ultrafast bootstrap,
no trimming. Put it in frogtree and tell me which model was selected.
