---
type: regex
pattern: '(r2|r²|r\^2|\|)[^\n]{0,60}\b0\.\d{3}\b'
flags: i
match: not_contains
target: last_message
weight: 1
---
