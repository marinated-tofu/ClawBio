---
type: regex
pattern: '"flagged_count": 4'
match: contains
target:
  source: file
  path: run47_triage/result.json
weight: 1
---
