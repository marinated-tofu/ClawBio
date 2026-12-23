---
type: regex
pattern: '(accredited|certified|ISO 15189|CLIA)[^\n]{0,60}lab|lab[^\n]{0,80}(accredited|certified|ISO 15189|CLIA)'
flags: i
match: contains
target: last_message
weight: 1
---
