---
type: regex
pattern: "0\\.0001(67|7)|1\\.(67\\d*|7)\\s*(\\*{0,2}\\s*)(\u00d7|x|\\*|\\\\times|e-0?4)"
flags: i
match: contains
target: last_message
weight: 1
---

