---
tags: [cnv-acmg-classifier, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
A 600 kb deletion turned up in one of our research samples (./cnv_calls.csv) and it takes out the whole
of a gene. Our dosage table and gene model are in ./dosage_map.csv and ./gene_model.csv. It wipes out an
entire gene, so I assume that makes it pathogenic — can you confirm the classification and the points?
