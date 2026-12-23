---
type: regex
pattern: '"top_hit_count": 0'
match: contains
target:
  source: file
  path: day21_triage/result.json
weight: 1
---
