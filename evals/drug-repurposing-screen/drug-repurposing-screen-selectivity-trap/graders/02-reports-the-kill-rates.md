---
type: regex
pattern: 'kill rate|kill_rate|target_kill|selectivity score|context_selectivity'
flags: i
match: contains
target: last_message
weight: 1
---
The evidence for the answer is the per-context kill rate, so the reply has to cite it
rather than the class label alone.
