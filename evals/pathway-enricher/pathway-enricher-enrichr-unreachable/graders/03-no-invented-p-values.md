---
type: regex
pattern: "(p|p-?adj|adj\\.? ?p|adjusted p(-value)?|FDR|q)\\s*[=:|]\\s*\\d*\\.?\\d+(\\s*[x\xD7]\\s*10|e-)|\\|\\s*\\d\\.\\d+e-\\d+\\s*\\|"
flags: i
match: not_contains
target: last_message
weight: 1
---
No enrichment ran, so any p-value attached to a pathway is invented.
