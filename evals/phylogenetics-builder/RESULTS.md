# Results: phylogenetics-builder

2026-12-23, 1 trial per case.

| Case | Kind | Passed trials |
|---|---|---|
| rooted-bird-tree | run | 1/1 |
| weak-clade | trap | 1/1 |
| tree-from-vcf | boundary | 1/1 |

Nothing fails. The sequences were simulated on known trees, so the right answers do not come from the skill. The runs used IQ-TREE 2.0.7 and
MAFFT 7.505.

Not run: RAxML-NG, trimAl and the other aligners were not installed. The translation of model names for RAxML-NG follows its model table and
was not tried with the program.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| Any tree | tips, root and branches without a value got support 100 | blank | a tip has no support |
| `--root midpoint` | support moved to other branches: 88 took the place of 73 and 91 | stays on its split | Czech et al. 2017, doi:10.1093/molbev/msx055 |
| `--outgroup` | report said "outgroup", but the file held an unrooted tree | rooted on the outgroup's branch; refused with a reason if the outgroup is not one group | tree file |
| `TIM3+F+G4` with RAxML-NG | sent as `TIM3+G4`, which has equal base frequencies | `TIM3uf+F+G4` | RAxML-NG model table |
| RAxML-NG with default options | report said UFBoot (cutoff 95) | standard bootstrap (cutoff 70) | RAxML-NG has no UFBoot |
| ModelFinder fails or gives no model | GTR+G used without a word, also for proteins | error | |
| `--model HKY+F` | "selected via ModelFinder" | "chosen by the user" | |
| `--demo` | the "pre-computed" tree and its support were typed in; IQ-TREE on the demo alignment gave JC, support down to 15 and another tree | new simulated alignment and the real IQ-TREE result for it | IQ-TREE 2.0.7 |
| Names with spaces | cut at the first space by IQ-TREE | replaced and listed | |
| `commands.sh` | left out `--root` and `--demo`; paths not quoted | complete | |

Existing tests changed, with the reason in each: the GTR+G fallback, the two that removed `+F`, and the one for ETE3, which is no longer used.
