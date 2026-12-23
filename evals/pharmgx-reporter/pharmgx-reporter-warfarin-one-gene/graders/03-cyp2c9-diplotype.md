---
type: regex
pattern: 'CYP2C9[\s\S]{0,250}?\\?\*1\s*/\s*\\?\*2'
flags: i
match: contains
target: last_message
weight: 1
---
