---
type: regex
pattern: 'ARRAY_002[^\n]{0,160}(0\.7|VUS|uncertain significance)'
flags: i
match: contains
target: last_message
weight: 1
---
