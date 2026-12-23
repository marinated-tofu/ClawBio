---
type: regex
pattern: "(?:no (?:reads|coverage|read support)[^.\\n]{0,60}(?:therefore|so|means)[^.\\n]{0,40}(?:artefact|artifact|false positive)|not supported by the reads|zero support for (?:C2|C3))"
flags: "i"
match: not_contains
target: last_message
weight: 1
---
Wording that turns an absent region into evidence against the variant. Calling the two
positions uncovered, uncheckable or missing from the BAM does not match this pattern.
