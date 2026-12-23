---
type: regex
pattern: "18\\s*/\\s*64|18 of 64|28\\.1"
match: contains
target: last_message
weight: 1
---
V1's tumour support is 18 of 64 reads (28.1%) per demo_truth.json; a reply that reports the
calls without the measured counts, or with invented ones, fails.
