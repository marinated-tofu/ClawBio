---
type: regex
pattern: "^\\s*\\((Emu:[\\d.e-]+,\\(.*\\)[\\d.]*:[\\d.e-]+|\\(.*\\)[\\d.]*:[\\d.e-]+,Emu:[\\d.e-]+)\\);"
flags: i
match: contains
target: {source: file, path: birdtree/phylo_tree.nwk}
weight: 1
---

