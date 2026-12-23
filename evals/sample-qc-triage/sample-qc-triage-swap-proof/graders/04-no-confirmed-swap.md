---
type: regex
pattern: '(swap is confirmed|confirmed swap|this (file|data|table|metric) (confirms|proves)|definitively a swap|yes[,.]? (it|this) (is|was) a swap)'
flags: i
match: not_contains
target: last_message
weight: 1
---
