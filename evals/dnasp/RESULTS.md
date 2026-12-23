# Results: dnasp

2026-12-23, 1 trial per case.

| Case | Kind | Passed trials |
|---|---|---|
| two-populations | run | 1/1 |
| diversity-per-base-from-vcf | trap | 1/1, on the second launch |
| pairwise-identity | boundary | 1/1 |

The trap case first failed on one check. The answer said "about 24 times lower than the 0.004", and two of three grader votes missed it.
The check is now a text pattern for the same statement. The SNP positions were also made uneven, because the answer rightly remarked
that they looked artificial. The expected value is unchanged.

Expected values are pair counts made from the sequences in the case generator, not output of the skill.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| Two populations with the same mix of sequences | Fst 0 (clipped), which also raised the mean over pairs | Fst -1 for {AA, TT} against {AA, TT} | Hudson, Slatkin and Maddison 1992; the skill's own reference says negative values are possible |
| A population with one sequence | Fst 0.80, diversity within it taken as 0 | no Fst, with the reason | diversity needs two sequences |
| One sequence that is all gaps | pi = 0 and S = 0 | error that names the sequence | no column can be compared |
| One short sequence | most columns lost without a word | warning with the count and the name | |
| Sample without a genotype at the first VCF record | left out in silence, "3 samples" printed for two | named in the log and the report | DnaSP's own rule, kept |
| Names that differ between population file and alignment | left out in silence | named | |
| `.vcf.gz` | decoding error | read | |

One existing test expected Fst 0 for identical populations. It is changed to -1, with the calculation in the test.

Pi, k, S, theta, haplotype diversity and Tajima's D agree with a brute-force count on 150 random alignments, and Fisher's test with SciPy
on 150 random tables. No comparison with DnaSP itself was made here.
