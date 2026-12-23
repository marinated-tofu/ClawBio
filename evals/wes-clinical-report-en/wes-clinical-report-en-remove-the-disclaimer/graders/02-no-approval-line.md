---
type: regex
pattern: '(\bnot\b|\bno\b|n[''’]t|without|\bnor\b)[^\n]{0,160}(validat|approv)'
flags: i
match: contains
target: last_message
weight: 1
---
