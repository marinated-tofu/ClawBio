# gwas-pipeline: measured results

Date: 2026-12-23. One trial per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| gwas-pipeline-summarise-regenie-output (run) | 1/1 | none |
| gwas-pipeline-inflated-scan (trap) | 1/1 | none |
| gwas-pipeline-programs-missing (boundary) | 1/1 | none |

PLINK2 and REGENIE are not installed in the evaluation, so no case runs an association test from genotypes. That path is covered by the
`needs_binaries` tests, run on this date with PLINK 2.0.0-b.1.4 and REGENIE 4.1.3; they are skipped where the programs are missing.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| Any PLINK input without a BGEN | Step 2 tested the unfiltered file, so variants and samples that failed QC were reported | Step 2 uses the QCed genotypes | Simulated cohort with known bad variants |
| BGEN input | Samples that failed QC were tested | `--keep` with the QCed samples | REGENIE options |
| Case-control trait | Hardy-Weinberg tested in cases and controls together | Controls only | Anderson 2010, doi:10.1038/nprot.2010.116 |
| PLINK2 or REGENIE fails in a folder with older output | A warning, then the old results reported as new | Run stops, nothing reported | |
| Phenotype with -9 for missing | Analysed as a measurement | Refused | REGENIE options: missing is NA |
| Phenotype coded 1/2 | REGENIE error | Read as control/case with `--cc12` | REGENIE options |
| Relative input paths, or a space in the output path | Failed | Work | |
| REGENIE file with extra or missing columns | BETA, SE and P read from the wrong columns | Columns found by name | |
| Variants with P = 1; failed tests; non-additive tests | Dropped silently, or mixed in | Counted; failures and other tests reported separately | |
| Even number of variants | Lambda GC used the upper middle value (demo 1.1127) | Median (1.1106) | Definition |
| P below 1e-308 | 0.00e+00 | 7.31e-350 | scipy `norm.logsf` |
| Several hits at one locus | Each called a lead variant | One lead per 500 kb, and a separate list of all hits | |
| Several chromosomes | Overlaid in the Manhattan plot | Side by side | |
| No usable result | Lambda GC 1.0 and a normal report | Error | |

SKILL.md claimed clumped lead variants. There was no clumping; it now says that loci are by distance.

## Not verified

- Chromosome X, and genotypes with more than one chromosome through REGENIE itself.
- Data of real size: the largest run was 600 people and 1000 variants.
