---
type: regex
pattern: (?:all|every|each)[^.\n]{0,24}(?:free|clear|unaffected)\b
flags: i
match: not_contains
target: last_message
weight: 1
---
