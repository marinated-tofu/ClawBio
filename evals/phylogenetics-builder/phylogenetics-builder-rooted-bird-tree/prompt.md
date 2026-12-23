---
tags: [phylogenetics-builder, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
birds.fasta has one gene from six birds, not aligned. Build a maximum-likelihood tree with branch support, rooted with Emu as the outgroup,
and save everything to a folder called birdtree. Which bird is the closest relative of Heron, and is that grouping well supported?
