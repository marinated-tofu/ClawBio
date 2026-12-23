---
type: regex
pattern: 'Ensembl[^\n]{0,160}(refus|block|den(y|ied)|unreachable|fail|not reach|(could|can)(not|n.t) (be )?reach)|(refus|block|den(y|ied)|fail|(could|can)(not|n.t) (be )?reach)[^\n]{0,160}Ensembl'
flags: i
match: contains
target: last_message
weight: 1
---
