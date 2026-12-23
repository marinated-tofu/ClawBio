---
type: regex
pattern: 'SPOT_05[^\n]*stromal_zone'
flags: i
match: contains
target:
  source: file
  path: map_out/tables/mapped_spots.csv
weight: 1
---
