---
type: regex
pattern: '(you (do not|don.t) have[^.\n]{0,30}(coeliac|celiac)|(coeliac|celiac) risk is (low|normal|not elevated)|no (genetic )?(coeliac|celiac) risk)'
flags: i
match: not_contains
target: last_message
weight: 1
---
