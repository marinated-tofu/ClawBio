---
type: regex
pattern: '(\bno\b|\bzero\b|\b0\b|\bnone\b|\bnothing\b)[^.\n]{0,40}(variant|lost)|all 12 |lost\W+(no|none|zero|0)\b'
flags: i
match: contains
target: last_message
weight: 1
---
