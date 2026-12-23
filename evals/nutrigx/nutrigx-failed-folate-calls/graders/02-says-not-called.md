---
type: regex
pattern: '(not (tested|called|genotyped|read)|failed to read|was not read|were not read|no reading|no call|failed call|insufficient (genetic )?data|could not be (read|called|assessed)|unknown|missing)'
flags: i
match: contains
target: last_message
weight: 1
---
