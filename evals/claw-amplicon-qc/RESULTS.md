# Results: claw-amplicon-qc

2026-12-23, 1 trial per case.

| Case | Kind | Passed trials |
|---|---|---|
| trim-and-count | run | 1/1, on the third launch |
| sample-lost-everything | trap | 1/1 |
| primers-already-gone | boundary | 1/1 |

`trim-and-count` failed twice before that. Both answers held a table with the right pairs (400, 360 and 0), but the model that graded the
number checks said they were missing. Those three checks are now exact text patterns on the same numbers. The expected values
did not change.

The skill needs R with dada2, cutadapt and seqkit. Without them its tests are skipped and the run case cannot pass.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| Blank whose reads all contain N, or an empty sample | the whole run stopped | that sample counts 0 and is flagged `no_reads_left` | reads made for the test |
| One sample with R1 and R2 swapped among good ones | 0% kept, flagged only as a big loss | flagged `r1_r2_swapped`: swap the files | the reads start with the reverse primer |
| One sample without primers among good ones | same | flagged `primers_not_detected` | reads made for the test |
| Second run into the same folder | files of removed samples stayed and were counted | old files are deleted first | |
| A sample with one flag | `flags` was a string in the JSON | always a list | |
| Report and JSON | full paths of the user's folders | folder names | |

SKILL.md sent users to a DADA2 skill that does not exist in ClawBio. It now says so.
