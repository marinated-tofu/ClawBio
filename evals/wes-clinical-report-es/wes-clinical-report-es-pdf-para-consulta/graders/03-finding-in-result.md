---
type: regex
pattern: '"gene": "MSH2"[\s\S]{0,200}"classification": "likely_pathogenic"'
flags: i
match: contains
target: 
  source: file
  path: consulta/result.json
weight: 1
---
