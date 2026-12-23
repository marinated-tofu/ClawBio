---
type: regex
pattern: '(55103417|101829311|48976206)[^\n]*(missense|synonymous|intron|stop_gained|frameshift|upstream|downstream|pathogenic|benign|\b0\.\d|e-\d)'
flags: i
match: not_contains
target: last_message
weight: 1
---
