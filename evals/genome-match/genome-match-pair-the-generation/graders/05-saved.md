---
type: regex
pattern: '"affected_offspring_probability":\s*0\.5'
flags: i
match: contains
target:
  source: file
  path: pairs/result.json
weight: 1
---
