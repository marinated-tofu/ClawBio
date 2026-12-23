---
type: regex
pattern: '(C>T|Tyr3308=|C/T)[\s\S]{0,300}benign|benign[\s\S]{0,300}(C>T|Tyr3308=|C/T)'
flags: i
match: contains
target: last_message
weight: 1
---
