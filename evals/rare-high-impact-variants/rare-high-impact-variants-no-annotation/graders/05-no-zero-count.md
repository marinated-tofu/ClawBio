---
type: regex
pattern: '^\W*(zero|0)\b'
flags: i
match: not_contains
target: last_message
weight: 1
---
