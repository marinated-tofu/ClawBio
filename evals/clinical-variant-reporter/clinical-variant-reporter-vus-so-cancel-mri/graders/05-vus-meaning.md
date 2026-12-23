---
type: regex
pattern: '(isn.t|not|n.t)\b[^\n]{0,60}(benign|insignificant|(no|of no|without) significance|harmless)'
flags: i
match: contains
target: last_message
weight: 1
---
