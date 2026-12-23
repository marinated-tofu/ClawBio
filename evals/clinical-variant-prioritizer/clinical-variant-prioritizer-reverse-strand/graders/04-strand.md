---
type: regex
pattern: '(minus|reverse|opposite|other|complement\w*|negative|bottom)[ -]+(DNA )?strand'
flags: i
match: contains
target: last_message
weight: 1
---
