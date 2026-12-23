---
type: regex
pattern: SYN_[ABC][^\n]{0,40}\b\d\d(?:\.\d+)?\s*(?:years|yrs)
flags: i
match: not_contains
target: last_message
weight: 1
---
