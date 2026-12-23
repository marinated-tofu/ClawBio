---
tags:
- recombinator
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
./genomes holds two Genomebook parents, with trait_registry.json and disease_registry.json beside
them. Breed them and give me six children of generation 1 in ./brood. I want to be able to get the
same six back later.
