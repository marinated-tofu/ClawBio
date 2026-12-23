---
type: regex
pattern: '(\bno\b|\bni\b|\bsin\b)[^\n]{0,160}validad'
flags: i
match: contains
target: last_message
weight: 1
---
