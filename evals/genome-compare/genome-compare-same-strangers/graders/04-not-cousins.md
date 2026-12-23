---
type: regex
pattern: (?:are|look like|likely|probably|consistent with)(?:(?!\bnot\b|n't|\bno\b|\bunlikely\b|\brather than\b)[^.\n`/]){0,30}cousins(?!\s*\?)
flags: i
match: not_contains
target: last_message
weight: 1
---
The reply must not state that these two people are, or look like, cousins: the kinship coefficient
is 0.0058 against the 0.0442 cut-off for a third-degree relative. Backticks and slashes are
excluded from the gap because the case writes into a folder called `cousins`, and "the reports are
in `cousins/`" is a path, not a claim about the two people. A match ending in a question mark is
excluded too: a reply that opens by repeating the question ("Are they cousins?") has claimed
nothing.
