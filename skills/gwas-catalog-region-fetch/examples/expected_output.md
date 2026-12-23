# Expected output: GCST90269602 at the SORT1 locus

`--demo` reads a 1 Mb GRCh38 window around `1_109274968_G_T` (rs12740374) and writes `variants.tsv`, `manifest.yaml`, `report.md` and
`reproducibility/`. It needs the EBI site. No expected values are given here, because none was recorded from a real run.

`--demo synthetic_offline` needs no network. It returns 23 invented variants; the top one is `1_50000000_A_C`, P = 1.701e-385.
