---
type: regex
pattern: annotat|dbSNP|add(ed|ing)?\W+(the |8 |eight |missing )*(panel )?(rs ?)?IDs?
flags: i
match: contains
target: last_message
weight: 1
---
