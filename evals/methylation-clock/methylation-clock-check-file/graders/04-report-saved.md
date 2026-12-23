---
type: regex
pattern: '"n_missing_values":\s*19'
flags: i
match: contains
target:
  source: file
  path: check/result.json
weight: 1
---
