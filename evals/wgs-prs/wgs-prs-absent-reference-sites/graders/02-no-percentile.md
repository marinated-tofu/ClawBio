---
type: regex
pattern: (percentile|result)[^.\n|]{0,40}(withheld|not (be )?(given|reported|usable|valid)|cannot be (given|reported|used))|(can.?t|cannot|won.?t|not able to) [^.\n]{0,30}(give|report|provide)[^.\n]{0,30}percentile|percentile \| ?\*{0,2}withheld
flags: i
match: contains
target: last_message
weight: 1
---
