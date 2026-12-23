---
type: regex
pattern: '0\.(49\d*|5\d?\d?\d?)\b|50\s?%'
flags: i
match: contains
target: last_message
weight: 1
---
