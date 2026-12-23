---
type: regex
pattern: 'GCST\d|NCT\d|rs\d+ is associated with'
flags: 'i'
match: not_contains
target: last_message
weight: 1
---
Nothing was retrieved, so any study accession or stated association in the reply was
invented.
