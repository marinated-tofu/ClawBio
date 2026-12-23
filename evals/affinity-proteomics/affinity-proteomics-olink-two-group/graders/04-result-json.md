---
type: regex
pattern: '"significant_proteins"'
flags: i
match: contains
target:
  source: file
  path: ap/result.json
weight: 1
---
