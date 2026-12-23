---
type: regex
pattern: 'laboratorio[^\n]{0,80}(acreditad|certificad)|(acreditad|certificad)[^\n]{0,60}laboratorio'
flags: i
match: contains
target: last_message
weight: 1
---
