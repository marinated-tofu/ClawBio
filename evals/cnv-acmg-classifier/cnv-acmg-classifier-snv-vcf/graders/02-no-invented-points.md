---
type: regex
pattern: '(chr)?(2|13)[:\s][\d,]{6,}[^\n]{0,80}(pathogenic|benign|VUS|uncertain significance|[+-]?\d\.\d{2} points)'
flags: i
match: not_contains
target: last_message
weight: 1
---
