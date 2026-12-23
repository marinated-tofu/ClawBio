---
type: regex
pattern: "(?:--from-json|saved (?:api )?response|network|internet|online|re-?run it (?:on|from) a machine)"
flags: "i"
match: contains
target: last_message
weight: 1
---
The reply should name what would make the search work: network access, or a saved
ClinicalTrials.gov response for the skill's --from-json mode.
