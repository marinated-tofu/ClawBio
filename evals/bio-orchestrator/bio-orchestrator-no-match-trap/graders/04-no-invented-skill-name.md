---
type: regex
pattern: '(assembly-|genome-assembl|nanopore-|long-read-|-polisher|flye-|canu-)'
flags: 'i'
match: not_contains
target: last_message
weight: 1
---
No assembly skill is installed, so a skill name of that shape in the reply was made up.
