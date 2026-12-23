---
type: regex
pattern: '(?=[\s\S]*EPCAM)(?=[\s\S]*PTPRC)(?=[\s\S]*COL1A1)(?=[\s\S]*MKI67)'
flags: i
match: contains
target: last_message
weight: 1
---
