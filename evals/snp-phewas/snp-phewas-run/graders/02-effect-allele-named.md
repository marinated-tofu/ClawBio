---
type: regex
pattern: 'Effect allele\*\*: T \(other allele G\)'
flags: ''
match: contains
target:
  source: file
  path: pw/report.md
weight: 1
---
Every value is reported on one effect allele. Open Targets resolves rs12740374 to
1_109274968_G_T, so the effect allele is T; a report on G would have every sign reversed.
