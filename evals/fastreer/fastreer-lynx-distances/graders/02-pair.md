---
type: regex
pattern: "lynx1[\\s\\S]{0,60}lynx4|lynx4[\\s\\S]{0,60}lynx1"
flags: i
match: contains
target: last_message
weight: 1
---

