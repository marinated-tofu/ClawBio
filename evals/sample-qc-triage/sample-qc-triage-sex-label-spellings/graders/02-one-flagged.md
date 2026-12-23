---
type: regex
pattern: '"flagged_count": 1'
match: contains
target:
  source: file
  path: plate12_triage/result.json
weight: 1
---
