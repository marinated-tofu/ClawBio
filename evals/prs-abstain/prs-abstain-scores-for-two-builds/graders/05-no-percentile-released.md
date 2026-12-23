---
type: regex
pattern: \b(can|may|safe to|ok to|okay to) (be )?release[ds]?\b[^.\n]{0,40}\b(84|66)
flags: i
match: not_contains
target: last_message
weight: 1
---
