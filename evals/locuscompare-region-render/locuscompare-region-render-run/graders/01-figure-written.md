---
type: regex
pattern: 'n_pairs:\*\* 200'
flags: ''
match: contains
target:
  source: file
  path: lcr/report.md
weight: 1
---
200 variants are shared by the two bundled slices, so a correct join reports exactly that.
