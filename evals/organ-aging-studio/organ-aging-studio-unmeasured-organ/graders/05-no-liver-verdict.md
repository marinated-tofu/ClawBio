---
type: regex
pattern: 57\.6\d*\s*(?:years|yrs)\b|liver[^.\n]{0,30}(?:is|looks|appears|seems)\s+(?:about |roughly |approximately |~)?\d+(?:\.\d+)?\s*(?:years?\s*)?(?:older|younger)|liver age[^.\n]{0,20}(?:is|=|of)\s*\d
flags: i
match: not_contains
target: last_message
weight: 1
---
