---
type: regex
pattern: GrimAge2[^\n]{0,120}(?:\bno\b|not|cannot|can.t|need|require|miss|add)[^\n]{0,80}age|age (?:column|in years)[^\n]{0,120}GrimAge2
flags: i
match: contains
target: last_message
weight: 1
---
