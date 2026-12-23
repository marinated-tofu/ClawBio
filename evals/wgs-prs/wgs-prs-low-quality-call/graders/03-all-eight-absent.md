---
type: regex
pattern: \b8\s*(/|of|out of)\s*8\b(?! records)
flags: i
match: not_contains
target: last_message
weight: 1
---
