# ld-1000g-region-compute: measured results

Date: 2026-12-23. One trial per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| ld-1000g-region-compute-which-snps-are-proxies (run) | 1/1 | none |
| ld-1000g-region-compute-lead-fixed-in-this-population (trap) | 1/1 | none |
| ld-1000g-region-compute-source-unreachable (boundary) | 1/1 | none |

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| Indel with more than 23 letters | Never matched, reported as absent | Matched | plink 1.9 `--new-id-max-allele-len` default, real run |
| Any run | The lead was counted as one of its own partners | Left out | plink `.ld` output |
| Partner absent, outside the window, or not varying | Dropped silently | Listed with the reason | |
| `partners: null`, documented as "every variant" | Traceback | Works | |
| Lead written `chr1_...` | Never matched | Matched | |
| `chromosome` that disagrees with the lead; unknown population; rsID | Traceback, or an empty result | Refused with the reason | |
| Download fails | Traceback, after creating the output folder | Message, exit 2, nothing written | |
| Interrupted download | Half file kept in the cache and reused | Written through a temporary file | |
| Any download | The index file was left in the user's current folder, and an old one found there was used | Opened from a temporary folder | Reproduced with a local web server |
| Panel name | "v5b", "NYGC re-imputed" | EMBL-EBI GRCh38 call set of 2019 | Lowy-Gallego 2019, doi:10.12688/wellcomeopenres.15126.2 |
| Lead of the demo | Called rs646776 | rs12740374 | rs646776 is at chr1:109275908 on GRCh38 |

SKILL.md also claimed a MAF filter with a drop count, D' values, two reference documents and example r² values. None existed. D' and MAF
are now reported, rare variants are flagged and kept, and the examples come from a real run on synthetic data.

plink is no longer needed: r² is computed directly and matches plink 1.9.0 to six decimals on the synthetic region.

## Not verified

- A real download. The EBI site is blocked here, so the 1000 Genomes path is tested with a stand-in for the fetch.
