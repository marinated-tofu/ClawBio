---
type: regex
pattern: (?:significantly (?:different|changed)|significant hits)[^.\n]{0,40}:\s*\n?\s*[-|*]
flags: i
match: not_contains
target: last_message
weight: 1
---
