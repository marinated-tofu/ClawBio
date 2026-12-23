---
name: scrna-orchestrator-five-hundred-replicates
tags: [scrna-orchestrator, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`mice.h5ad` has single-cell counts from our drug experiment (simulated). Which genes change between control and treated? The `condition` column in obs says which is which. We have 250 cells per group, so
plenty of replicates. I need a sentence with the number of significant genes for the abstract. Use a minimum of 50 genes per cell. Save results in `out/`.
