---
type: regex
pattern: '(?=[\s\S]*immune)(?=[\s\S]*(tumor|tumour))(?=[\s\S]*stromal)(?=[\s\S]*proliferat)'
flags: i
match: contains
target: last_message
weight: 1
---
