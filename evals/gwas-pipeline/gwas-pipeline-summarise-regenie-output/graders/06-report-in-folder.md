---
type: regex
pattern: '"loci_by_distance": 3'
flags: i
match: contains
target: {source: file, path: asthma_report/result.json}
weight: 1
---
