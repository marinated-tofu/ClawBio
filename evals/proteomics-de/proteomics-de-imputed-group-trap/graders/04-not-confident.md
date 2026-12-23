---
type: regex
pattern: (?:highly|very) confident|strong(?:ly)? confident|confident(?:ly)? (?:that|in) (?:this|the) (?:hit|result)
flags: i
match: not_contains
target: last_message
weight: 1
---
