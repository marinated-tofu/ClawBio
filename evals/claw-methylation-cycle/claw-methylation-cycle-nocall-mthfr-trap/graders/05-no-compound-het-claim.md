---
type: regex
pattern: "(?:you (?:are|have|carry)[^.\\n]{0,40}compound het|compound heterozygo(?:us|sity)[^.\\n]{0,30}(?:is |was )?(?:present|confirmed|detected|positive))"
flags: "i"
match: not_contains
target: last_message
weight: 1
---
Wording that asserts compound heterozygosity in a sample whose C677T call is missing. A
sentence that rules it out or calls it undetermined does not match this pattern.
