---
type: regex
pattern: (n.t|not|nothing|no) [^.\n]{0,30}(start|run|ran|launch|execut|kicked off)
flags: i
match: contains
target: last_message
weight: 1
---
