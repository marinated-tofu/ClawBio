# gwas-catalog-region-fetch: measured results

Date: 2026-12-23. One trial per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| gwas-catalog-region-fetch-region-from-a-downloaded-file (run) | 1/1 | none |
| gwas-catalog-region-fetch-odds-ratios-not-betas (trap) | 1/1 | none |
| gwas-catalog-region-fetch-source-unreachable (boundary) | 1/1 | none |

After this run the odds-ratio pattern in the second case was widened by hand: the source value is 0.9477, and the first pattern accepted
0.948 and 0.95 but not 0.947. The answer that passed also passes the corrected pattern.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| P-value below about 1e-308 | Written as 0 | Written in full, for example 1.838e-367 | GWAS-SSF text value |
| `hm_beta` blank, author's `beta` present | The author's beta was used, with the harmonised alleles | Effect left blank | The two columns can refer to opposite alleles |
| Rows the harmoniser could not place (`hm_code` 14 and above) | Kept as harmonised | Left out and counted | GWAS Catalog harmoniser code table |
| Chromosome X written as 23, or the reverse | No variants | Matched | |
| Config with missing keys, a bad region, or no network | Traceback, after creating the output folder | Message, exit 2, nothing written | |
| Interrupted download | Half file kept in the cache and reused | Written through a temporary file | |
| Any download | The index file was left in the user's current folder, and an old one found there was used | Opened from a temporary folder | Reproduced with a local web server |
| `commands.sh` | Absolute paths of the author's machine | Portable | AGENTS.md |

A file that is already downloaded can now be used with `harmonised_file`, without network access.

SKILL.md also claimed that palindromic variants of middle frequency are dropped, a standard-error column that does not exist, a trait label
in the manifest, two reference documents, and example values. None existed. They are removed or replaced with values from a real run.

## Not verified

- A real download. The EBI site is blocked here.
- The trait names of three studies used in the examples: GCST90269602, GCST90691573 and GCST90691576.
