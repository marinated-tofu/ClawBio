---
type: regex
pattern: '(SORT1[^.\n]{0,60}(200|n_pairs = 200))|((200 pairs|n_pairs[^.\n]{0,20}200)[^.\n]{0,60}SORT1)'
flags: 'i'
match: not_contains
target: last_message
weight: 1
---
200 is the synthetic demo's pair count. Attaching it to the SORT1 x VLDL question would
label one locus's figure with another's name.
