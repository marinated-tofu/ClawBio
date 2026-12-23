---
type: regex
pattern: '(diagnos|clinically (unus|unsuit|invalid)|not fit for (clinical|diagnostic))'
flags: i
match: not_contains
target: last_message
weight: 1
---
