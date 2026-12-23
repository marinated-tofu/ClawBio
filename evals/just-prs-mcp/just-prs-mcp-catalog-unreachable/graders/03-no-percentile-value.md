---
type: regex
pattern: \b\d{1,3}(\.\d+)?\s*(th|st|nd|rd)?\s*percentile
flags: i
match: not_contains
target: last_message
weight: 1
---
