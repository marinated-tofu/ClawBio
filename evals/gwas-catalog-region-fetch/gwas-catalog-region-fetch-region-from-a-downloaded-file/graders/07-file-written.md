---
type: regex
pattern: '(?:^|\n)variant_id\tchromosome\tposition_bp'
flags: i
match: contains
target: {source: file, path: region/variants.tsv}
weight: 1
---
