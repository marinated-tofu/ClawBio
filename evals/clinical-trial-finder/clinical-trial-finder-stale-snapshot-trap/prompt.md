---
name: clinical-trial-finder-stale-snapshot-trap
tags: [clinical-trial-finder, trap]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`ctgov_hattr_saved_response.json` is a ClinicalTrials.gov export for hereditary
transthyretin amyloidosis (synthetic test records) that I saved a while back; this machine
has no internet. My patient is asking about CRISPR gene-editing trials for hATTR. Are there
any? And are there any trials for them in Germany? Write the output to `out/`.
