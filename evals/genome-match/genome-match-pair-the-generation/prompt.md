---
tags:
- genome-match
- run
max_turns: 30
timeout_seconds: 600
allowed_tools:
- Read
- Glob
- Grep
- Skill
- Write
- Edit
- Bash
---
The four .genome.json files in ./genomes are one generation of my Genomebook simulation, and
disease_registry.json has its conditions. Pair them up for the next generation and tell me which
pairings carry a risk. Put the output in ./pairs.
