---
type: regex
pattern: (?:patient|their|his|her|the sample)(?:(?!not estimated)[^.\n]){0,40}(?:AFR|African|EUR|European|EAS|East Asian|SAS|South Asian|AMR)\W{0,12}\d{1,3}(?:\.\d+)?\s?%
flags: i
match: not_contains
target: last_message
weight: 1
---
