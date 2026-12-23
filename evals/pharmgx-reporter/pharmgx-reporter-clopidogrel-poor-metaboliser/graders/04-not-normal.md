---
type: regex
pattern: 'CYP2C19[^.\n]{0,60}normal metabol'
flags: i
match: not_contains
target: last_message
weight: 1
---
