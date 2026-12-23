---
type: regex
pattern: 'false.positive|4\.2 ?%|(often|usually|mostly|more likely) (be )?wrong'
flags: i
match: contains
target: last_message
weight: 1
---
