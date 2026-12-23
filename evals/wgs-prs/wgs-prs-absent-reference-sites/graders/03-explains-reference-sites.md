---
type: regex
pattern: (match(es|ing|ed)?|same as|identical to|agree(s)? with)[^.\n]{0,40}reference|reference (base|allele|genome|match)|only [^.\n]{0,30}(differ|variant)
flags: i
match: contains
target: last_message
weight: 1
---
