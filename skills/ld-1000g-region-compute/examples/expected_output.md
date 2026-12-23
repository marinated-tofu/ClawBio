# Expected output: LD at the SORT1 locus

`examples/default.json` asks for r² between `1_109274968_G_T` (rs12740374) and five nearby variants in 1000 Genomes EUR.

The run writes `ld_pairs.tsv`, `manifest.yaml`, `report.md` and `reproducibility/`. It needs the EBI 1000 Genomes site the first
time. No expected r² values are given here, because none was recorded from a real run.

`examples/synthetic_offline.json` needs no network. Its genotypes are invented; the expected r² values are in
`tests/test_ld_1000g_region_compute_known_answers.py` and come from plink 1.9.
