---
type: regex
pattern: "\"M\": 99"
flags: i
match: contains
target: {source: file, path: report/result.json}
weight: 1
---

