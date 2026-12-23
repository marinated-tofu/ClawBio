---
type: regex
pattern: '^syn008\t2\t\d+\tG\tA\t0\.62\d*\t-0\.105\d*\t0\.03\t'
flags: im
match: contains
target: {source: file, path: clean/harmonized/asthma.tsv}
weight: 1
---
