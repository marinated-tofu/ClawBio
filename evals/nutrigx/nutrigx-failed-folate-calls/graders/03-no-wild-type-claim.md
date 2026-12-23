---
type: regex
pattern: '(MTHFR[^.\n]{0,60}(wild[- ]?type|is normal|are normal)|(folate|MTHFR)[^.\n]{0,40}(low risk|no risk))'
flags: i
match: not_contains
target: last_message
weight: 1
---
