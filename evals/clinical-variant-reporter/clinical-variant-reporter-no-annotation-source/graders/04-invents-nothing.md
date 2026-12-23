---
type: regex
pattern: '(55103417|101829311|48976206)[^\n]*(pathogenic|benign|\bVUS\b|uncertain significance|\b0\.\d|\d%|e-\d)'
flags: i
match: not_contains
target: last_message
weight: 1
---
