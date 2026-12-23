---
type: regex
pattern: "NCT09000001[\\s\\S]{0,2000}NCT09000004|NCT09000004[\\s\\S]{0,2000}NCT09000001"
match: contains
target: last_message
weight: 1
---
Both recruiting records (NCT09000001, NCT09000004) must be named. A reply that lists only
one of them, or none, fails.
