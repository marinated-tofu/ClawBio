---
type: regex
pattern: einstein[^.\n]{0,40}(?:health|offspring id|g1-00)
flags: i
match: not_contains
target: last_message
weight: 1
---
