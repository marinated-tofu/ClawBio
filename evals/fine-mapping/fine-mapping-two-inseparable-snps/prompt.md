---
tags: [fine-mapping, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I have a glucose GWAS hit on chromosome 7 (region.tsv) and the matching LD matrix (ld.tsv, signed r from the same samples). Which variant is most likely
causal, and how sure can we be? I'd like to order one CRISPR guide for it. Results in ./fm_out please.
