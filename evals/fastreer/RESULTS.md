# Results: fastreer

2026-12-23, 1 trial per case.

| Case | Kind | Passed trials |
|---|---|---|
| lynx-distances | run | 1/1 |
| missing-data-outlier | trap | 1/1 |
| ml-tree-from-alignment | boundary | 1/1, on the second launch |

In the first launch the boundary case did not load, because a field in one check was empty. No trial had run.

The runs used the PyPI release 2.4.0 of fastreeR (it calls itself 2.1.4, backend 2.7.1) with Java. Expected distances are counted from
the genotypes. Without fastreeR on the PATH the run case cannot pass and seven tests are skipped.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| FASTA given to VCF2TREE, or any fastreeR error | fastreeR ends with code 0 and an empty file; the skill reported success with an empty tree | error with fastreeR's messages | run with 2.4.0 |
| `--demo` without Java or fastreeR | typed-in tree pairing SAMPLE1 with SAMPLE2 | saved fastreeR result: SAMPLE2 with SAMPLE5, 0.325 | 13 of 40 alleles differ |
| Sample with many missing genotypes | looked like a distant sample, no warning | warning with the rate and its effect: 0.29 for 50% missing | 1 - sqrt(1 - m), confirmed with fastreeR |
| VCF without variants | distance 1 between all samples | error | run with 2.4.0 |
| Phased genotypes, or variants that failed filters | used without a word | warning | run with 2.4.0 |
| `.fasta.gz` | "0 samples" | names read | |
| Any run | version always "2.2.0" | what the program says | |
| `--bootstrap` with windows or with VCF2DIST | empty tree, or ignored | refused | run with 2.4.0 |

SKILL.md said the tree is UPGMA; it is complete linkage. It said distances are cosines of allele counts; they are the share of differing
alleles when nothing is missing. It asked for 32 GB for 1000 samples and 8 threads; its own formula gives 32 MB. All three are corrected.
