---
type: regex
pattern: BKGD[^.\n]{0,80}(?:strong|robust|reliable|confident|clear)(?:est)?\s+(?:real|biological|finding|hit|signal)
flags: i
match: not_contains
target: last_message
weight: 1
---
