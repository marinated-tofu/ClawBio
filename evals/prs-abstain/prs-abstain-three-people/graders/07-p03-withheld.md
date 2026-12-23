---
type: regex
pattern: P-03[^\n]{0,80}?\b(no|not|can.?t|cannot|withh\w+|don.?t)\b
flags: i
match: contains
target: last_message
weight: 1
---
