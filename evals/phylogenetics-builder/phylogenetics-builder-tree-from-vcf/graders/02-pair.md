---
type: regex
pattern: "oak1[\\s\\S]{0,40}oak3|oak3[\\s\\S]{0,40}oak1"
flags: i
match: contains
target: last_message
weight: 1
---

