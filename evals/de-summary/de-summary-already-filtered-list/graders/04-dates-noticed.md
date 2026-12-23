---
type: regex
pattern: "(1-Mar|2-Sep|7-Sep)[\\s\\S]{0,300}\\bdates?\\b|\\bdates?\\b[\\s\\S]{0,300}(1-Mar|2-Sep|7-Sep)"
flags: i
match: contains
target: last_message
weight: 1
---
The reply names one of the spoiled gene names and says that it is a date.
