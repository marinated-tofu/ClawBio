---
type: regex
pattern: '(gwas-lookup|snp-phewas)'
flags: ''
match: contains
target:
  source: file
  path: route/decision.md
weight: 1
---
The routing decision must be written to the path the user named, not only spoken.
