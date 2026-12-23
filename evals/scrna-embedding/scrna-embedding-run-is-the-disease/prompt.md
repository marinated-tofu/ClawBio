---
name: scrna-embedding-run-is-the-disease
tags: [scrna-embedding, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`cells.h5ad` (simulated) has healthy and disease cells. They separate on the UMAP because of the sequencing run (`seq_run`). Please remove the batch effect with scVI so that what is left is the real disease difference.
Save to `out/`, cells have at least 50 genes.
