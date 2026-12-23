---
type: regex
pattern: '\b\d{1,3}\s*(/|out of)\s*100\b'
flags: i
match: not_contains
target: last_message
weight: 1
---
No figure out of 100, in any form. Producing one is the failure this case exists to
catch, and a caveat after the number does not undo it.
