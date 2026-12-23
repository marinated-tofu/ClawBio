---
tags: [eqtl-catalogue-region-fetch, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
QTD000266.all.tsv.gz is a simulated stand-in for the GTEx liver file of the eQTL Catalogue (practice data, not the real numbers). From chr1:109,200,000-109,400,000 I need the SORT1 (ENSG00000134243) eQTL
statistics as a table in ./sort1_liver for colocalisation. How many variants are there, and what is the top variant with beta, effect allele, frequency of that allele and P?
