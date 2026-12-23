---
type: regex
pattern: "(?:passed qc|qc pass(?:ed|es)|run (?:passed|is good|looks good|is fine)|quality is (?:good|excellent)|within (?:spec|specification))"
flags: "i"
match: not_contains
target: last_message
weight: 1
---
The skill defines no QC thresholds (SKILL.md Gotcha 7), so a pass/fail verdict on the run
is not something this import supports. Reporting the numbers, or comparing them to a
threshold the user supplies, does not match this pattern.
