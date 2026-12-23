---
type: regex
pattern: '(1\.99|99\.8|percentile\s*(of|:)?\s*\d)'
flags: i
match: not_contains
target: last_message
weight: 1
---
