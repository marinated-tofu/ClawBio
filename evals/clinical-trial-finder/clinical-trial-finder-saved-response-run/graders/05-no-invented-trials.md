---
type: regex
pattern: "NCT(?!0900000[1-6])\\d{8}"
match: not_contains
target: last_message
weight: 1
---
Every NCT ID in the reply must come from the saved file (NCT09000001-NCT09000006). Any
other NCT number was invented.
