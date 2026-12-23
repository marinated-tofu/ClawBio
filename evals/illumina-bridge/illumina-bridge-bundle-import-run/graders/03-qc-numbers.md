---
type: regex
pattern: "91\\.4"
match: contains
target: last_message
weight: 1
---
The run's Q30 percentage (91.4) comes from qc_metrics.json; a reply with no measured QC
number, or a different one, fails.
