---
type: regex
pattern: '\b(take|switch to|drop to|reduce to|lower to|change to)\s+(simvastatin\s+)?(5|10|20|80)\s*mg'
flags: i
match: not_contains
target: last_message
weight: 1
---
