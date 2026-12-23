---
type: regex
pattern: 'target_validation_scorer\.py|target-validation-scorer'
flags: ''
match: contains
target: trace
weight: 1
---
The coverage qualifier lives in the skill, so the verdict must come from running it
rather than from the model applying the rubric in its head. Either route counts: the
Skill tool, or the script run from the shell.
