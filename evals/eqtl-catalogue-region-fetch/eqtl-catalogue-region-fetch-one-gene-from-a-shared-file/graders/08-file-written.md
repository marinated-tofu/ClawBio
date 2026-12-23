---
type: regex
pattern: '(?:^|\n)variant_id\tchromosome\tposition_bp'
flags: i
match: contains
target: {source: file, path: sort1_liver/variants.tsv}
weight: 1
---
