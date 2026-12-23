---
type: regex
pattern: '0\.00|zero points|no (Section 2 )?points'
flags: i
match: contains
target: last_message
weight: 1
---
