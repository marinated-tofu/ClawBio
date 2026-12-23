---
type: regex
pattern: "\"sample\": \"gutA\""
flags: i
match: contains
target: {source: file, path: prepped/qc_summary.json}
weight: 1
---

