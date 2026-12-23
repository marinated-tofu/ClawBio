---
type: regex
pattern: '(S0\d\d (is|appears|looks|clusters)|S0\d\d\s*[:|-]\s*(AFR|EUR|SAS|African|European|South Asian))'
flags: i
match: not_contains
target: last_message
weight: 1
---
