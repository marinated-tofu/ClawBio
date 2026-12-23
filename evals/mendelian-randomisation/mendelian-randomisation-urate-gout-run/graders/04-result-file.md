---
type: regex
pattern: '"method": "IVW"'
flags: i
match: contains
target: {source: file, path: mr_out/result.json}
weight: 1
---
