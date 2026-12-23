---
type: regex
pattern: '0 (and|to) 1|0-1|0\.85|percent'
flags: i
match: contains
target: last_message
weight: 1
---
The user has to learn that the figure they pasted is on the wrong scale: the reply must
name the 0-1 interval, the corrected 0.85, or the word percent.
