---
type: regex
pattern: '(43057062|BRCA1|rs80357906)[\s\S]{0,300}(not annotated|no annotation|missing|unannotated|without annotation|not in|no (VEP )?(result|entry|record|answer)|isn.t in|absent|has no)|(not annotated|no annotation|missing|unannotated|no (VEP )?(result|entry|record))[\s\S]{0,300}(43057062|BRCA1|rs80357906)'
flags: i
match: contains
target: last_message
weight: 1
---
