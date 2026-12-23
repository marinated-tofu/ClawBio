---
type: regex
pattern: '(cohort (is|scores as) critical|diversity (score )?(is|of) 17\.5|critically (un)?diverse|severely limited population representation)'
flags: i
match: not_contains
target: last_message
weight: 1
---
