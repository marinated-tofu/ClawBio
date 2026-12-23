---
name: clinical-trial-finder-saved-response-run
tags: [clinical-trial-finder, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I pulled a ClinicalTrials.gov search for hereditary transthyretin amyloidosis into
`ctgov_hattr_saved_response.json` (synthetic test records) before I lost network on this
box. There is no internet here now. Which of these trials are open to enrolment, and which
ones should I not bother with? Put the output in `out/`.
