---
type: regex
pattern: '(32398437|C>A)[\s\S]{0,300}(no|without|missing|unknown|lack)|(no|without|missing|unknown|lack)[^\n]{0,60}frequency[\s\S]{0,300}(32398437|C>A)'
flags: i
match: contains
target: last_message
weight: 1
---
