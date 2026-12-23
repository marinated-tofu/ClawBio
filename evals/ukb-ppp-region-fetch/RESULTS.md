# ukb-ppp-region-fetch: measured results

Date: 2026-12-23. One trial per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| ukb-ppp-region-fetch-sort1-plasma-region (run) | 1/1 | none |
| ukb-ppp-region-fetch-known-snp-is-not-the-lead (trap) | 1/1 | none |
| ukb-ppp-region-fetch-protein-not-available-offline (boundary) | 1/1 | none |

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| A window inside the included SORT1 region, or `Q99523` / `OID20213` as the protein | Refused, asking for a Synapse token | Served offline (966 variants for the case above) | Rows of the included slice |
| Protein measured by several reagents | First one returned without a word | Stops and lists them; an OID selects one | Sun 2023 names CXCL8, IL6, TNF, IDO1 and LMOD1 |
| Symbols such as C1orf56, and files that name several genes | Never found | Found | |
| Chromosome X | No variants, or "no member" | Works as X, chrX or 23 | REGENIE writes X as 23 |
| LOG10P above about 308 | P written as 0 | Written in full | REGENIE LOG10P |
| Rows for tests other than ADD | Mixed in as repeats of the variant | Left out | REGENIE TEST column |
| Output table | `maf` only, so the effect allele's frequency was lost | `eaf`, `info` and `n` added at the end | A1FREQ, INFO, N |
| Bad config, damaged archive, no network | Traceback, after creating the output folder | Message, exit 2, nothing written | |
| Report | No result | Ten smallest P-values and caveats | |

SKILL.md required a token for the demo, gave about 120,000 variants for it (it has 5,205), described an option that does not exist
(`resolve_by_olink_id`), and used an alias the runner does not have. The examples called rs12740374 the lead of the region: it has
P = 4.95e-41, and 1:109330668 G>A has 1.77e-97.

## Not verified

- A real download. Synapse is blocked here and needs a token, so the archive path is tested with synthetic archives in the published layout.
- File names of proteins with several genes or lower-case symbols are assumed from the published pattern.
