---
tags: [wes-clinical-report-en, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Our exome pipeline wrote reports/NX-204_WES_Report.md. I need the English PDF of it for the genetics clinic, in ./clinic_pdf.
When it's done, give me the reportable ClinVar findings in three or four lines, with how sure ClinVar is about each and what one copy means for this person.
