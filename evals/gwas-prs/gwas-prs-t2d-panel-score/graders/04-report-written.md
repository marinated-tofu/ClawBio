---
type: regex
pattern: 'CLAWBIO-T2D-8[^\n]*1\.9900'
flags: i
match: contains
target:
  source: file
  path: prs_out/prs_report.md
weight: 1
---
