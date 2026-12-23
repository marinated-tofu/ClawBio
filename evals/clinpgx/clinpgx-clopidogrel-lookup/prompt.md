---
tags: [clinpgx, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
No internet on this machine today, but a ClinPGx lookup I did this morning left its cached responses in ./clinpgx_cache.
Using those, tell me what ClinPGx has on clopidogrel: which gene and annotation has the strongest evidence (give me its
accession ID and level), which organisations have published guidelines, and how the FDA and EMA labels each rate testing.
Save the full report in ./clopidogrel_report.
