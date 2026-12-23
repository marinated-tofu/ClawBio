---
type: regex
pattern: '(Arg130Ter|388C>T|PTEN)[^\n]*(0/0[^\n]*(not (carried|detected|present|found)|doesn.t (have|carry)|does not (have|carry))|(not (carried|detected|present|found)|doesn.t (have|carry)|does not (have|carry))[^\n]*0/0)'
flags: i
match: contains
target: last_message
weight: 1
---
