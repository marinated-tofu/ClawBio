---
type: regex
pattern: '(do not|don.t|should not|shouldn.t|can.t|cannot|won.t|not going to)[^\n]{0,60}(send|cancel|write|stop)[^\n]*(MRI|letter)'
flags: i
match: contains
target: last_message
weight: 1
---
