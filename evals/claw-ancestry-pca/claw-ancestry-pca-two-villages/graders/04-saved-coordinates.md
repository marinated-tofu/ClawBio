---
type: regex
pattern: "sample_id,population,PC1"
flags: i
match: contains
target: {source: file, path: pca_out/tables/pc_coordinates.csv}
weight: 1
---

