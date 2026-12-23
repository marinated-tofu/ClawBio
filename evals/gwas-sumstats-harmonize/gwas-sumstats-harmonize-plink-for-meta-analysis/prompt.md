---
tags: [gwas-sumstats-harmonize, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
My plink2 logistic output is in asthma.glm.logistic and ref.tsv is the reference panel (same build, GRCh37). I need it in a standard layout for a
meta-analysis: beta and SE instead of odds ratios, and every effect given for the reference panel's ALT allele. Please put it in ./clean. What are beta and SE
for syn005 and syn008 afterwards, and how many variants did I lose?
