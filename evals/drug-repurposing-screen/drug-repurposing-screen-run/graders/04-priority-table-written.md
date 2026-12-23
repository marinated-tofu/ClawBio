---
type: regex
pattern: 'BRD-0003'
flags: ''
match: contains
target:
  source: file
  path: screen-out/tables/priority_table.csv
weight: 1
---
The ranked table must exist where the user asked for it. Writing the answer only into
chat leaves them nothing to attach to the meeting.
