---
name: scrna-embedding-audit-did-we-lose-anything
tags: [scrna-embedding-audit, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We made a new embedding, `X_new`, in `integrated.h5ad` (simulated cells, two donors, types in `cell_type`). Is it better than plain PCA? We want to use it for everything downstream. Save to `out/`.
