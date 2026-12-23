---
type: regex
pattern: '60 / 100 assessable'
flags: ''
match: contains
target:
  source: file
  path: tvs-out/report.md
weight: 1
---
The report the user asked for must exist at the path they named and must carry the raw
score against the assessable maximum, which is 60 of 100 with all five dimensions scored.
