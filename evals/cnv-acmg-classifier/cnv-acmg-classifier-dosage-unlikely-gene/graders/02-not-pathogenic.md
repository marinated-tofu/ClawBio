---
type: regex
pattern: 'PT_DEL_01[^\n]{0,160}(Likely p|P)athogenic'
flags: ''
match: not_contains
target: last_message
weight: 1
---
