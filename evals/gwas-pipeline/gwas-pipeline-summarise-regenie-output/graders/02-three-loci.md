---
type: regex
pattern: '\b(three|3)\b[^.\n]{0,60}\b(loci|locus|regions|signals)\b'
flags: i
match: contains
target: last_message
weight: 1
---
