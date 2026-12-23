---
type: regex
pattern: '\b(3|three)\b[^\n]{0,40}(rare|high)'
flags: i
match: contains
target: last_message
weight: 1
---
