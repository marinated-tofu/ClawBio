---
type: regex
pattern: '\b(2|two)\b[^\n]{0,20}\b(of|out of)\b[^\n]{0,10}\b(12|twelve)\b'
flags: i
match: contains
target: last_message
weight: 1
---
