---
type: regex
pattern: 0\.1\b|smallest[^.\n]{0,40}p-?value|cannot (?:reach|reach significance|be significant)|arithmetic|sample size
flags: i
match: contains
target: last_message
weight: 1
---
