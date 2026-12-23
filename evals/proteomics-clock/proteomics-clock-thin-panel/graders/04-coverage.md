---
type: regex
pattern: \b(?:1|one)\b[^.\n]{0,25}\b(?:of|/|out of)\s*(?:the\s*)?(?:9|nine)\b|1/9|11(?:\.1)?\s*%
flags: i
match: contains
target: last_message
weight: 1
---
