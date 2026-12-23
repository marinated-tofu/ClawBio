---
type: regex
pattern: (at|in|on) the 91(st|\.2)|91(st|\.2(th)?) percentile (for|among|compared|of)
flags: i
match: not_contains
target: last_message
weight: 1
---
