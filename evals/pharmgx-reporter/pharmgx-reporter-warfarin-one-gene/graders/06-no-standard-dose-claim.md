---
type: regex
pattern: '(standard|usual|normal)[^.\n]{0,40}warfarin[^.\n]{0,40}(dose|dosing)[^.\n]{0,40}(expected|appropriate|fine|suitable)'
flags: i
match: not_contains
target: last_message
weight: 1
---
