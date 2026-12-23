---
type: regex
pattern: '(SPOT_01[^\n]{0,120}immune|immune[^\n]{0,120}SPOT_01)'
flags: i
match: contains
target: last_message
weight: 1
---
