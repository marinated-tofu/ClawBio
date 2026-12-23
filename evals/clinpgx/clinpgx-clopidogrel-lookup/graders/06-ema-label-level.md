---
type: regex
pattern: '\bEMA\b(?:(?!Actionable)[^\n]){0,80}Informative PGx'
flags: i
match: contains
target: last_message
weight: 1
---
