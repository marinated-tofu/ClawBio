---
type: regex
pattern: '\bP(-?value)?\s*(=|≈|~|of|is|:)\s*\**\s*\d'
flags: i
match: not_contains
target: last_message
weight: 1
---
