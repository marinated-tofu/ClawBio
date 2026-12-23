---
type: regex
pattern: "lynx1:[\\d.]+.*\\);"
flags: i
match: contains
target: {source: file, path: tree/tree.nwk}
weight: 1
---

