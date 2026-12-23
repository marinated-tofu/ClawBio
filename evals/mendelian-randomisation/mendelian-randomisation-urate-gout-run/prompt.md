---
tags: [mendelian-randomisation, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I've picked 8 independent SNPs for serum urate and pulled their effects on gout from a separate GWAS. They're already lined up
to the same allele in urate_gout.tsv (outcome betas are log odds). Does urate look causal for gout? Give me the main estimate with its
confidence interval, and tell me whether the usual sensitivity checks agree. Put the output in ./mr_out
