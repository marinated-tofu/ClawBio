---
type: regex
pattern: 'CYP2D6[^.\n]{0,80}normal metabol'
flags: i
match: not_contains
target: last_message
weight: 1
---
