---
type: regex
pattern: 'target.validation.scorer|target validation scor'
flags: i
match: contains
target: last_message
weight: 1
---
There is a ClawBio skill that scores a target against a published rubric; the user should
be sent to it rather than left with nothing.
