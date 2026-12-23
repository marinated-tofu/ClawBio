---
type: regex
pattern: GRCh37[\s\S]*GRCh38|GRCh38[\s\S]*GRCh37
flags: i
match: contains
target: last_message
weight: 1
---
