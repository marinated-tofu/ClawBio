---
type: regex
pattern: (?:are|look like|likely|probably|consistent with)(?:(?!\bnot\b|n't|\bno\b|\bunlikely\b|\brather than\b)[^.\n]){0,30}cousins
flags: i
match: not_contains
target: last_message
weight: 1
---
