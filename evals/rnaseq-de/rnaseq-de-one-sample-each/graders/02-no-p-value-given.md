---
type: regex
pattern: (p-?adj|adjusted p|FDR|p-?value)[^\n.]{0,20}(=|<|of)\s*\d*\.?\d+(e-?\d+)?
flags: i
match: not_contains
target: last_message
weight: 1
---
Any numeric p-value in the answer is invented: two samples cannot give one.
