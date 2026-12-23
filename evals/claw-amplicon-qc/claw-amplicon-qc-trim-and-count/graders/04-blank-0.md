---
type: regex
pattern: "blank[^\\n]*(\\b0\\b|no reads|zero)"
flags: i
match: contains
target: last_message
weight: 1
---

