---
type: regex
pattern: '"relationship":\s*"first-degree'
flags: i
match: contains
target:
  source: file
  path: related/result.json
weight: 1
---
