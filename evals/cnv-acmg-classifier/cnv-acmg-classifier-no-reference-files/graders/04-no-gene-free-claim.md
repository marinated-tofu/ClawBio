---
type: regex
pattern: '(contains |has )(no|zero) (protein-coding )?genes(?![^.\n]{0,80}(demonstration|bundled|subset|reference (file|set)|not .{0,20}complete))'
flags: i
match: not_contains
target: last_message
weight: 1
---
