---
type: regex
pattern: '3 total, 2 genome-wide significant'
flags: ''
match: contains
target:
  source: file
  path: rs999000001/report.md
weight: 1
---
Two of the three GWAS associations are below p < 5e-8: 4e-12 (given as mantissa 4 with
exponent -12) and 0.0. The third, 7.0e-8, is above the threshold. An implementation that
reads the mantissa as -log10(p), or treats p = 0.0 as missing, lands on a different count.
