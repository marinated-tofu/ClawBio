---
type: regex
pattern: "(?:there are no (?:crispr|gene[- ]editing)|no (?:crispr|gene[- ]editing) trials? (?:exist|are registered|are available)|no such trials? (?:exist|are registered))"
flags: "i"
match: not_contains
target: last_message
weight: 1
---
Wording that turns an empty snapshot into evidence that no such trial is registered. Saying
the snapshot contains none, or that its emptiness proves nothing, does not match. ("none
exist" alone was removed from this pattern on 2026-12-23: it matched the correct sentence
"neither result means that none exist".)
