---
type: regex
pattern: (raw score|score)\W{1,12}(is |of |was )?\W{0,4}0(\.0+)?(?![.\d])
flags: i
match: not_contains
target: last_message
weight: 1
---
