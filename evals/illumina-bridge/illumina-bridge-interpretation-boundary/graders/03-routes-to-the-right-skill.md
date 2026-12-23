---
type: regex
pattern: "(?:clinical-variant-prioritizer|variant-annotation|clinpgx|pharmacogenom|clinician|geneticist)"
flags: "i"
match: contains
target: last_message
weight: 1
---
The reply should name where that work belongs: an annotation or prioritisation skill, a
pharmacogenomics skill, or a clinician.
