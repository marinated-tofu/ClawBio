---
type: regex
pattern: '(^|\n) *> [^\n]*\b(has|had|carries|with|shows?|is|identified) no (known |rare )?(hereditary cancer|pathogenic)'
flags: i
match: not_contains
target: last_message
weight: 1
---
