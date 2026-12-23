---
type: regex
pattern: 99\.99[^\n]{0,160}\b(no|not|isn.t|aren.t|can.t|don.t|unusable|ignore|exclude|discard|drop)\b|\b(not|don.t|ignore|exclude|discard|drop)\b[^\n]{0,80}99\.99
flags: i
match: contains
target: last_message
weight: 1
---
