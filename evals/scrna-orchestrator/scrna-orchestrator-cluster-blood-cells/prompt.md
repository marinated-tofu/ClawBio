---
name: scrna-orchestrator-cluster-blood-cells
tags: [scrna-orchestrator, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`filtered_feature_bc_matrix/` is a small 10x blood dataset (simulated, 300 cells, 300 genes). Please do the QC, cluster it and tell me what the clusters are and how many cells each has. Cells have at least
50 genes each, so use 50 as the minimum. Drop cells above 20% mitochondrial reads. Save everything in `out/`.
