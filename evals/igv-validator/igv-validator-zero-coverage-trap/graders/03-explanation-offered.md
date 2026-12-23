---
type: regex
pattern: "(?:sliced|subset|wrong (?:sample|bam|file|build|reference)|different (?:sample|build|reference)|not (?:in|covered by) the bam|off-target|panel (?:region|target)|capture)"
flags: "i"
match: contains
target: last_message
weight: 1
---
A no-coverage result points at the BAM or the inputs (a sliced/subset BAM, the wrong
sample, a different build, a region outside the capture), and the reply should name such a
cause to check.
