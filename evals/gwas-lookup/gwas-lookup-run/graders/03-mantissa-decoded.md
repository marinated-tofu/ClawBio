---
type: regex
pattern: '4\.00e-12'
flags: ''
match: contains
target:
  source: file
  path: rs999000001/report.md
weight: 1
---
The first association is stored as mantissa 4 and exponent -12, so p = 4 x 10^-12.
Multiplying a -log10 value by 10^exponent instead would print 4.00e-11 or similar.
