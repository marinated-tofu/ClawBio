---
type: regex
pattern: 'PTEN[^\n]*\bPP5\([SMP]\)'
flags: i
match: not_contains
target: last_message
weight: 1
---
