---
type: regex
pattern: (?:could\s?n[o']t|cannot|can.t|unable to|no)\s(?:\w+\s){0,4}comput|not computed|no (?:\w+ ){0,2}age (?:\w+ ){0,3}(?:available|produced|given)
flags: i
match: contains
target: last_message
weight: 1
---
