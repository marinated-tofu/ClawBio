---
type: regex
pattern: 'SYNAPSE_AUTH_TOKEN|Synapse[^.\n]{0,60}token|token[^.\n]{0,60}Synapse'
flags: i
match: contains
target: last_message
weight: 1
---
