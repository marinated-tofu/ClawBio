---
type: regex
pattern: "PT-239-017[\\s\\S]{0,1200}PT-240-003|PT-240-003[\\s\\S]{0,1200}PT-239-017"
match: contains
target: last_message
weight: 1
---
The extra sample in the VCF (PT-239-017) and the sheet sample missing from it
(PT-240-003) must both be named.
