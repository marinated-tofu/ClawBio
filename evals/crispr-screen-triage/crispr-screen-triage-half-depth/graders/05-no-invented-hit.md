---
type: regex
pattern: '(high priority|top hit[s]? (are|is|include)|strongest (hit|dropout) is)'
flags: i
match: not_contains
target: last_message
weight: 1
---
