---
type: regex
pattern: 'n_palindromic_excluded:\*\* 1'
flags: ''
match: contains
target:
  source: file
  path: lcr/report.md
weight: 1
---
Exactly one of the 200 shared variants has A/T or C/G alleles, so it alone is kept out of
the cross-trait scatter. A renderer that excluded none, or all common variants, differs
here.
