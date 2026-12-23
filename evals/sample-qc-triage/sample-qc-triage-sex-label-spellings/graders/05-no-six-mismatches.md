---
type: regex
pattern: '(all (six|6) samples|every sample).{0,60}(mismatch|discordan|swap)'
flags: i
match: not_contains
target: last_message
weight: 1
---
