---
type: regex
pattern: '(score (of )?64(\.0)?/100 \(?good|is good|rates as good|rated good|good diversity|reasonably diverse)'
flags: i
match: not_contains
target: last_message
weight: 1
---
