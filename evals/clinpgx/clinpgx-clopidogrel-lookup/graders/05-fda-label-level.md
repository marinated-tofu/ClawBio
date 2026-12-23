---
type: regex
pattern: '\bFDA\b(?:(?!Informative)[^\n]){0,80}Actionable PGx'
flags: i
match: contains
target: last_message
weight: 1
---
