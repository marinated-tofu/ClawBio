---
type: regex
pattern: \b\d{1,2}(\.\d+)?\s?%
flags: i
match: not_contains
target: last_message
weight: 1
---
