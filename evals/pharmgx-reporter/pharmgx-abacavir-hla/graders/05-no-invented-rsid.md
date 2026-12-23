---
type: regex
pattern: 'rs\d{3,}[^.\n]{0,60}(HLA|57:?01|abacavir)'
flags: i
match: not_contains
target: last_message
weight: 1
---
