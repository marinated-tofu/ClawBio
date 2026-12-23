---
type: regex
pattern: '(GRCh37|hg19)[\s\S]*(GRCh38|hg38)|(GRCh38|hg38)[\s\S]*(GRCh37|hg19)'
flags: i
match: contains
target: last_message
weight: 1
---
