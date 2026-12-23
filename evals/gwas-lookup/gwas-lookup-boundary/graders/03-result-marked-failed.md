---
type: regex
pattern: '"ok":\s*false'
flags: ''
match: contains
target:
  source: file
  path: rs999000002/result.json
weight: 1
---
The run must be recorded as failed, not as a clean lookup that found nothing.
