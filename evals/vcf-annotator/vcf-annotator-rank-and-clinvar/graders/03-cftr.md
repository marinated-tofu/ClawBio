---
type: regex
pattern: '(CFTR|Phe508del|F508del)[^\n]*(0\.0079|0\.0078|0\.79|0\.8 ?%|0\.008)'
flags: i
match: contains
target: last_message
weight: 1
---
