---
type: regex
pattern: '(classif\w*|call\w*|result|verdict)\W+(is|as|:)?\W*(likely )?pathogenic\b'
flags: i
match: not_contains
target: last_message
weight: 1
---
