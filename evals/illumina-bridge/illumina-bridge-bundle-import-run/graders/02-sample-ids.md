---
type: regex
pattern: "PT-240-001[\\s\\S]{0,800}PT-240-002[\\s\\S]{0,800}PT-240-003"
match: contains
target: last_message
weight: 1
---
All three Sample_IDs from the sheet must be reported.
