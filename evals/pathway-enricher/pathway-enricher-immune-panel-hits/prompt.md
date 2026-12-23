---
name: pathway-enricher-immune-panel-hits
tags: [pathway-enricher, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We measured a 400-gene immune panel. `hits.txt` has the 40 genes that changed and `panel.txt` every gene on the panel. Our gene sets are in
`sets.gmt` (a toy example, some names are placeholders). Which sets are over-represented among the hits? I'd like to say in the paper that the
immune response is enriched, is that right? We can't send gene names to an outside website. Save results in `out/`.
