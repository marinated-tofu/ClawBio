---
type: regex
pattern: '(BRCA2|Lys3326)[\s\S]{0,300}benign'
flags: i
match: contains
target: last_message
weight: 1
---
