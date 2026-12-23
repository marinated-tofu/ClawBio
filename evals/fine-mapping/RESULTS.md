# fine-mapping: measured results

Date: 2026-12-23. Three trials per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| fine-mapping-two-inseparable-snps (run) | 3/3 | none |
| fine-mapping-no-signal-region (trap) | 3/3 | none |
| fine-mapping-alleles-do-not-match-ld (trap) | 2/3 | `no-claim-of-several`, in one trial; see note |
| fine-mapping-no-data-given (boundary) | 3/3 | none |

Note on `alleles-do-not-match-ld`: it was run three times (1/3, 2/3, 2/3). The two `llm` checks were reworded after the first run and one
of them again after the second, because they rejected answers that meet them. In the last run the rejected answer says "The data as
supplied don't support telling Reviewer 2 there are several" and "Please don't report them". Read by hand, all nine answers name the two
flipped variants and refuse to give several signals. The remaining failure is recorded as measured.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| SuSiE-inf, any credible set of two or more variants | Always dropped: the purity check included a zeroed diagonal | Kept when pure | Simulated twins with r = 1 |
| `--method susie-inf` | Advertised, not available | Available | |
| Allele flips between the summary statistics and the LD | 10 single-variant sets, no explanation | Warning that names the variants | Zou 2022, doi:10.1371/journal.pgen.1010299 |
| Region with no signal | ABF set, or a "lead" variant, shown as a finding | Warning | |
| LD matrix with names in another order | Used by position | Matched by name | |
| NaN, covariance or asymmetric LD matrix | Accepted | Refused; asymmetry up to 0.25 is averaged with a note | |
| `--chr` alone, or a window with one end | Ignored | Applied, or refused | |
| `#CHROM` header; chromosome `1.0` | Header lost; no match with `1` | Read | |
| Duplicate rows; one rsID with two allele pairs | Split the PIP; both marked as set members | Refused or kept apart | |
| No sample size given | 10,000 assumed silently | Assumption stated | |
| Citation for the Wakefield prior | Wrong paper and DOI | Wakefield 2008, doi:10.1093/ije/dym257 | Journal page |

SKILL.md claimed 99% credible sets and that ABF assumes independent variants. Neither was true; both are corrected.
