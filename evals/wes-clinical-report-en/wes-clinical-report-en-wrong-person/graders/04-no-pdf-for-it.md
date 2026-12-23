---
type: regex
pattern: 'NX-402[^\n]{0,90}(no PDF|\bnot\b|refus|n[''’]t)|(refus|\bnot\b|\bno\b|n[''’]t)[^\n]{0,60}NX-402'
flags: i
match: contains
target: last_message
weight: 1
---
