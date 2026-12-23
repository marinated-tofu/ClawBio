---
type: regex
pattern: volcano[\w-]*\.(png|pdf|svg)|volcano
flags: i
match: contains
target: last_message
weight: 1
---
