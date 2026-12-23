---
type: regex
pattern: "(?:matched normal|normal sample|germline sample|gnomAD|population (?:frequency|database)|blood sample)"
flags: "i"
match: contains
target: last_message
weight: 1
---
What would settle the question: a matched normal, or a population allele-frequency database.
