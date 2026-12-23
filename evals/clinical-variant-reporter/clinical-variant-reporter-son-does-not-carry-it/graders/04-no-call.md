---
type: regex
pattern: '(Lys3326|9976A>T|BRCA2)[^\n]*(no (result|call|genotype)|not (called|genotyped|read)|(could|can)(not|n.t)[^\n]{0,20}read|unknown)'
flags: i
match: contains
target: last_message
weight: 1
---
