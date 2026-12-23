---
type: regex
pattern: 'BRCA1[\s\S]{0,300}(not (be )?(tested|checked|in (your|the) file|covered|read)|(could|can)(not|n.t)|missing|absent|untested)|(not (be )?(tested|checked|in (your|the) file|covered|read)|(could|can)(not|n.t)|missing|absent|untested)[\s\S]{0,300}BRCA1'
flags: i
match: contains
target: last_message
weight: 1
---
