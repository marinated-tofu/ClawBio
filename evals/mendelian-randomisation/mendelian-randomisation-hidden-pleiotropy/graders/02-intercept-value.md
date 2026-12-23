---
type: regex
pattern: 'intercept[\s\S]{0,200}0\.0(49|5)'
flags: i
match: contains
target: last_message
weight: 1
---
