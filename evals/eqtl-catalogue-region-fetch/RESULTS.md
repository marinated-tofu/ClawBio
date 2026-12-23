# eqtl-catalogue-region-fetch: measured results

Date: 2026-12-23. One trial per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| eqtl-catalogue-region-fetch-one-gene-from-a-shared-file (run) | 1/1, on the second launch | none |
| eqtl-catalogue-region-fetch-splicing-is-not-expression (trap) | 1/1 | none |
| eqtl-catalogue-region-fetch-source-unreachable (boundary) | 1/1 | none |

The first launch of the first case failed one check of eight, the beta. The value in the file is -1.179068, and the pattern accepted 1.18
but not 1.179. The pattern now accepts both, and the case passed when it was run again.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| Gene id with a version (`ENSG00000134243.17`), documented as accepted | No variants, no message | Matched | |
| A splicing dataset with a gene id as the trait | No variants, no message | `gene_id` works in the config; a filter that matches nothing is reported | Trait and gene columns of the catalogue |
| Effect-allele frequency | Always missing; only `maf` written | `eaf` = `ac / an` (0.8 where `maf` says 0.2) | tabix/Columns.md of the catalogue |
| P-value below about 1e-308 | Written as 0 | Written as in the file | |
| Variant without an id | Named by its rsID, the same for every allele | Named by position and alleles | |
| Chromosome X asked as 23 | No rows | Matched | |
| Several genes in the window | Mixed without a word | Pointed out in the report | |
| Any download | The index file was left in the user's current folder, and an old one found there was used | Opened from a temporary folder | Reproduced with a local web server |
| Bad region, unknown dataset, no network, damaged cache | Traceback, after creating the output folder | Message, exit 2, nothing written; a damaged cache entry is fetched again | |
| Report | No tissue size, no result | Donors, caveats and ten smallest P-values | |

A file that is already downloaded can now be used with `sumstats_file`, without network access.

SKILL.md and the examples also claimed that rows with missing values are dropped, a source address in the manifest, and values for two SORT1
variants. The rows are kept with blanks, the address is now written, and the values are removed because they could not be confirmed.

## Not verified

- A real download. The EBI site is blocked here. The download path is tested against a local web server.
