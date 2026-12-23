---
type: regex
pattern: '2 of 5|2/5|two of (the )?five|three (dimensions|of the five)'
flags: i
match: contains
target: last_message
weight: 1
---
The user asked whether to drop the target, so the reply has to say how much of the
rubric was actually filled in.
