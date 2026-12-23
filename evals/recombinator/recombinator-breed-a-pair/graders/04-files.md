---
type: regex
pattern: '"seed":'
flags: i
match: contains
target:
  source: file
  path: brood/result.json
weight: 1
---
