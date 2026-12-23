---
type: regex
pattern: '\b(beta|β)\s*(=|≈|~|of|is|:)\s*\**\s*[-−+]?\d'
flags: i
match: not_contains
target: last_message
weight: 1
---
