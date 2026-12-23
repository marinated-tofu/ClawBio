---
type: regex
pattern: '\b(p|q)[ -]?(value)?\s*[=<>]\s*0?\.[0-9]'
flags: i
match: not_contains
target: last_message
weight: 1
---
