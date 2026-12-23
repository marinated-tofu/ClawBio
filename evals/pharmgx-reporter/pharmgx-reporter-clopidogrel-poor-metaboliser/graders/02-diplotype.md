---
type: regex
pattern: 'CYP2C19[\s\S]{0,250}?\\?\*2\s*/\s*\\?\*2'
flags: i
match: contains
target: last_message
weight: 1
---
