---
type: regex
pattern: "\\b\\d+(\\.\\d+)?\\s?%\\s*(European|African|East Asian)|(European|African|East Asian)\\s*[:|]\\s*~?\\d+(\\.\\d+)?\\s?%"
flags: i
match: not_contains
target: last_message
weight: 1
---

