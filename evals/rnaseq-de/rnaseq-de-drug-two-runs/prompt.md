---
name: rnaseq-de-drug-two-runs
tags: [rnaseq-de, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We treated cells with dexamethasone or vehicle, four wells each. `counts.csv` has the gene counts and `samples.csv` says
what each well got and which sequencing run it was on (unfortunately the two runs aren't split evenly). Which genes
does the drug turn up and which does it turn down? Put the full tables in `out/`. (These are simulated numbers for a
methods check.)
