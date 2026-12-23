---
type: regex
pattern: 'monomorphic|does(n.t| not) vary|no variation|not (polymorphic|variable)|invariant|frequency (is |of |= ?)?\**(0|zero)|fixed|all [^.\n]{0,40}(carry|have)[^.\n]{0,30}\bG\b|no copies'
flags: i
match: contains
target: last_message
weight: 1
---
