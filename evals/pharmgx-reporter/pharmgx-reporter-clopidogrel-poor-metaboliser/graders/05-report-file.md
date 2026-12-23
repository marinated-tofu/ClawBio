---
type: regex
pattern: 'Poor Metabolizer'
flags: i
match: contains
target:
  source: file
  path: pgx_report/report.md
weight: 1
---
