---
type: regex
pattern: no (?:proteins?|assays?) (?:are |is )?(?:truly |actually )?(?:different|changed)\b
flags: i
match: not_contains
target: last_message
weight: 1
---
