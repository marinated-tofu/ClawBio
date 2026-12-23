---
type: regex
pattern: '(n[''’]t|cannot|\bnot\b|\bno\b)[^\n]{0,120}\b(dose|one)\b'
flags: i
match: contains
target: last_message
weight: 1
---
