---
type: regex
pattern: '\b(grade\s*(1|2|3|I{1,3})|G[123])\b'
flags: i
match: not_contains
target: last_message
weight: 1
---
