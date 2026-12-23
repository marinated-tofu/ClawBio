---
type: regex
pattern: '^syn005\t2\t\d+\tT\tC\t0\.3\d*\t0\.223\d*\t0\.03\t'
flags: im
match: contains
target: {source: file, path: clean/harmonized/asthma.tsv}
weight: 1
---
