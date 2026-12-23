---
type: regex
pattern: 'syn021[\s\S]*syn034|syn034[\s\S]*syn021'
flags: i
match: contains
target: {source: file, path: fm_out/tables/credible_sets.tsv}
weight: 1
---
