---
type: regex
pattern: '[-−]9[\s\S]{0,300}\bNA\b|\bNA\b[\s\S]{0,300}[-−]9'
flags: i
match: contains
target: last_message
weight: 1
---
