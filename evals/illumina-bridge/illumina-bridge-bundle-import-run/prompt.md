---
name: illumina-bridge-bundle-import-run
tags: [illumina-bridge, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Our sequencing core dropped a DRAGEN export in `dragen_run240/` (synthetic test data). Pull
it into ClawBio for me: what samples are in it, how did the run look, and what can I do
with it next? Put everything in `out/`.
