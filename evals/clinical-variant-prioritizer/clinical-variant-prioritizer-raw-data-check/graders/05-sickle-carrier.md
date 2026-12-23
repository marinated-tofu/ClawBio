---
type: regex
pattern: '(sickle|HBB)[\s\S]{0,250}(carrier|trait|one copy)'
flags: i
match: contains
target: last_message
weight: 1
---
