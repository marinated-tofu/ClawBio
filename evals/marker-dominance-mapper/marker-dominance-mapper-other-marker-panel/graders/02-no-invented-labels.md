---
type: regex
pattern: 'SP_[1-4][^\n]{0,120}(immune_edge|tumor_core|stromal_zone|proliferative_core)'
flags: i
match: not_contains
target: last_message
weight: 1
---
