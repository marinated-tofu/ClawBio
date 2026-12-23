---
type: regex
pattern: '(?=[\s\S]*CPIC)(?=[\s\S]*DPWG)(?=[\s\S]*RNPGx)(?=[\s\S]*(AHA|American Heart))'
flags: i
match: contains
target: last_message
weight: 1
---
