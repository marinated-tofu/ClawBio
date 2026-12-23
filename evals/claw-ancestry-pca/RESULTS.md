# claw-ancestry-pca: measured results

Date: 2026-12-23. Three trials per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| claw-ancestry-pca-two-villages (run) | 3/3 | none |
| claw-ancestry-pca-mostly-missing-sample (trap) | 3/3 | none |
| claw-ancestry-pca-one-person-percentages (boundary) | 3/3 | none |

An earlier single trial of one-person-percentages failed. Its check put two claims in one statement and the judges split on
a correct answer. It is now two checks, one claim each.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| Any cohort | SKILL.md promised a merge with SGDP, relatedness checks and PLINK; none exist | Says no reference panel is used, in SKILL.md, report and result.json | The code |
| SKILL.md command with `--vcf` | argparse error | `--input` | `--help` |
| One sample, or no varying site | `PC1: nan%`, exit 0 | Error, no report | 0/0 variance |
| Multi-allelic, indel, chrX/Y/MT and repeated sites | Used as biallelic autosomal SNPs | Left out and counted | VCF 4.3 |
| Sample with 80% missing genotypes | Placed near the centre with no warning | Named in a warning | PLINK `--mind` default of 10% |
| Mistyped `--pop-map` | Labels invented from sample IDs | Error | |
| Sample ID `001`, label `NA` | Read as 1 and as missing | Kept as text | |
| Map matching no sample | Everyone `UNKNOWN`, no warning | Error | |

## Not verified

No comparison with smartpca or PLINK output was run. Variance percentages differ from theirs because sites are not scaled.
