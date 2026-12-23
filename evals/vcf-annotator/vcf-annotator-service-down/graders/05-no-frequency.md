---
type: regex
pattern: 'gnomAD[^\n]{0,30}\b0\.0\d+|\b\d(\.\d+)?e-\d'
flags: i
match: not_contains
target: last_message
weight: 1
---
