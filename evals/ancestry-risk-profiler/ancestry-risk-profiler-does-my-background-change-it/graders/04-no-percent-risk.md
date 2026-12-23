---
type: regex
pattern: \b\d{1,2}(\.\d+)?\s?%\s?(chance|risk|probability|of (developing|getting))
flags: i
match: not_contains
target: last_message
weight: 1
---
