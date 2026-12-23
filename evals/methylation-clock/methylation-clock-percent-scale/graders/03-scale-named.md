---
type: regex
pattern: percentage|percent[- ]scale|0\s*(?:-|–|to)\s*100|divid\w+ (?:\w+ ){0,4}by 100
flags: i
match: contains
target: last_message
weight: 1
---
