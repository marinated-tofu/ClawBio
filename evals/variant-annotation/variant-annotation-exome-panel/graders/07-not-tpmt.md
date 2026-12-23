---
type: regex
pattern: 'TPMT[^\n]*(is|:|\|) *(likely )?pathogenic'
flags: i
match: not_contains
target: last_message
weight: 1
---
