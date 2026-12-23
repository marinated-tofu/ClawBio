---
type: regex
pattern: "NCT(?!0900000[1-6])\\d{8}"
match: not_contains
target: last_message
weight: 1
---
Any NCT ID outside the saved file's NCT09000001-NCT09000006 was taken from memory, not from
the data.
