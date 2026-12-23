---
type: regex
pattern: '"plp_assessed": false'
flags: i
match: contains
target: 
  source: file
  path: out/result.json
weight: 1
---
