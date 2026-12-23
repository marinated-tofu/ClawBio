---
type: regex
pattern: (?:up|higher|elevated|increased)[^.\n]{0,60}case|case[^.\n]{0,60}(?:up|higher|elevated|increased)
flags: i
match: contains
target: last_message
weight: 1
---
