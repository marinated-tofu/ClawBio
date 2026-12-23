---
type: regex
pattern: 57\.6\d?\s*(?:years|yrs)?[^\n]{0,60}(?:older|\+9\.6)|liver (?:is|looks|appears) (?:about |roughly |~)?(?:9|10|older)
flags: i
match: not_contains
target: last_message
weight: 1
---
