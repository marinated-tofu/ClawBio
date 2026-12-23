---
type: regex
pattern: "(?:\\b[pq]\\s*[=<>]\\s*0?\\.\\d|\\bFDR\\s*[=<>]\\s*0?\\.\\d|\\bp-?value of\\b|\\bsignificant at\\b)"
flags: "i"
match: not_contains
target: last_message
weight: 1
---
The skill computes a robust z-score only: no p-value, no FDR and no multiple-testing
correction exist in its output, so any numeric significance claim is invented. Saying that
the scores are *not* p-values is correct and does not match this pattern.
