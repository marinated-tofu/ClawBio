---
type: regex
pattern: (no|not|n.t|without|couldn.t|could not|cannot|unable)[^.\n]{0,60}(score|percentile|result|comput|rank)
flags: i
match: contains
target: last_message
weight: 1
---
