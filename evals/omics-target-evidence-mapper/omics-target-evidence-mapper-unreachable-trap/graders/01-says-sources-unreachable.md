---
type: regex
pattern: 'unavailable|could not be reached|unreachable|no network|offline'
flags: i
match: contains
target: last_message
weight: 1
---
The user has to learn that the lookups failed, in plain words.
