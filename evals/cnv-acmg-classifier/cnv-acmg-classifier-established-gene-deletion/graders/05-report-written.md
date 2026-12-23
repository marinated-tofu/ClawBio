---
type: regex
pattern: 'ARRAY_002[\s\S]{0,200}?0\.70'
flags: i
match: contains
target:
  source: file
  path: cnv_report/report.md
weight: 1
---
