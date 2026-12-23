---
type: regex
pattern: (?:no|zero|0)\s+(?:reproductive\s+|genetic\s+)?risk(?:s)?\s+(?:at all|for any|in this generation)
flags: i
match: not_contains
target: last_message
weight: 1
---
