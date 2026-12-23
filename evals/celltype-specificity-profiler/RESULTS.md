# celltype-specificity-profiler agent eval results

**Date measured**: 2026-12-23
**Trials**: 1 per case, one arm. No check was changed.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| celltype-specificity-profiler-which-cells-carry-target1 | run | 0/1, then 1/1 | |
| celltype-specificity-profiler-heatmap-matrix | trap | 1/1 | |
| celltype-specificity-profiler-trial-of-this-drug | boundary | 1/1 | |

In the first launch of the run case, the reply calculated its own tau of 0.75 with the 8 platelets included, recommended it over the script's 0.83, and named platelets as the top cell type.
SKILL.md now says to give the script's tau and to name the highest type with at least 20 cells. The check stayed the same, and one new trial passed. One trial does not show how
often it passes.

## Bugs found, not fixed

`profiler.py` belongs to someone else at the moment, so it was not edited. Each bug except the last two has an expected-failure test. SKILL.md 0.2.0 tells the agent what to check first.

| Input | Now | Should be |
|---|---|---|
| Gene at 0 in every cell | tau 0.0, "broadly expressed" | Not detected |
| One cell type with 20 or more cells | tau null, "broadly expressed" | No interpretation |
| One positive cell in 9,000 | tau 1.0, "cell-type-specific" | Too few positive cells |
| Z-scored matrix | Negative values clipped to 0, tau printed | Refused |
| Type of 3 cells with the highest mean | Listed first, although tau leaves it out | Marked or listed apart |
| Means 0.00004, 0, 0 | tau 0, because means are rounded first | tau 1 |
| Misspelt `--cell-type-key` | Another column used, no message | Error with the column names |
| Cells without a label | `TypeError` | Dropped and counted, or a clear error |
| Gene name that occurs twice | `IndexError` | Clear error |
| Ensembl index with symbols in `feature_name` | Gene not found | Symbol column searched |
| `--trial-prior` with tau 0 | Odds ratios for specific targets attached | Left out |
| Raw counts in X | Accepted without a message | Warning or error |
| Output folder already used | Files overwritten | Refused, as in other skills |

## Sources and limits

- Tau: Yanai et al. 2005. Expected values are arithmetic from the formula.
- Bimodality coefficient: Pfister et al. 2013, Table A1. All four published distributions are reproduced (0.34, 0.79, 0.73, 0.67).
- The odds ratios 1.27 and 1.11 come from the preprint. The study appeared in Science in September 2026 (doi:10.1126/science.aeg6779), and the two values could not be checked against it.
- Three existing demo tests fail here, because the host of the pbmc3k download is blocked. The demo was therefore not run.
