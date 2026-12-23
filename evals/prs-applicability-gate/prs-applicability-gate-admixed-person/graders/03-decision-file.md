---
type: regex
pattern: '"status": "RAW_ONLY"'
flags: ''
match: contains
target:
  source: file
  path: decision/result.json
weight: 1
---
