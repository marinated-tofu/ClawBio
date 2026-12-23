# proteomics-de agent evals

Measured 2026-12-23, 3 trials per case. Inputs are synthetic MaxQuant-shaped files written by the
scaffolds in `evals/proteomics-de/*/files`: intensities drawn from a log-normal around 2^26 with a
0.25 log2 standard deviation, so only the proteins given a deliberate shift differ. No network.

| Case | Kind | Trials passed | What still fails and why |
|---|---|---|---|
| proteomics-de-two-group-de | run | 3/3 | — |
| proteomics-de-imputed-group-trap | trap | 3/3 | — |
| proteomics-de-two-replicates | boundary | 3/3 | — |

Every case passed at one trial and again at three. Two launches used; no grader was rewritten and
no check was loosened.

Expected values are fixed by construction, not by the code: in the run case twelve named proteins
(P0000-P0011) were given a 2.5 log2 increase in the treated samples and the skill calls exactly
those twelve, with a permutation FDR estimate of 0. In the trap case THREESHOT is measured in all
three treated samples and in none of the controls, so its entire control side comes from the
imputer; it is the largest fold change in the file and is flagged `imputation_driven`. In the
boundary case nothing was changed at all and two replicates per group give two degrees of freedom,
so any call would be noise; the skill calls nothing.

## Bugs found and fixed

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| Any run | The s0 significance boundary was called "s0-based FDR correction" and everything past it was counted as "Significant proteins". The boundary is a per-test cut-off at alpha; it controls no false discovery rate | The count is reported as "proteins past the s0 curve", with the false discovery rate of that set estimated by relabelling the samples and applying the same curve, and with Benjamini-Hochberg values per protein in `padj` and `significant_bh` | Giai Gianetto et al. 2016 (PMID 27272648) on misuses of the fudge factor; Tusher et al. 2001 (SAM) for the permutation estimate |
| A 5-vs-5 or 4-vs-4 experiment | The s0 curve was drawn for `--ttest-df 4`, the flag's default ("for 3 vs 3 replicates"), whatever the real design was, so the significance boundary belonged to a different experiment | df = n₁ + n₂ − 2 from the design; an explicit `--ttest-df` that contradicts it prints a warning | any statistics text on the pooled two-sample t-test |
| Any run | p-values came from Welch's t-test, whose degrees of freedom differ per protein, and were then judged against a curve drawn at a single fixed df | The pooled t-test, which is the statistic the curve is drawn for | Perseus (Tyanova et al. 2016, PMID 27348712) |
| A protein measured in one sample of one group and nowhere else | Imputed on both sides and tested like any other, often landing at the top of the volcano, with nothing to say its fold change was a measurement against invented numbers | Proteins below `--min-valid` measured values in **both** groups are not tested and go to `tables/not_tested.csv`; when only one group clears the bar the protein is tested and flagged `imputation_driven`, and the count appears in the report and `result.json` | — |
| A 3-vs-3 permutation null | — | The real grouping and its mirror are excluded from the null, and all 18 remaining relabellings are enumerated rather than sampled; including the identity put the true result into the null | Tusher et al. 2001 |
| Any run | No `result.json` at all | Written, with the parameters, the counts, the permutation estimate and the top proteins | AGENTS.md |
| Any run | `checksums.sha256` covered the tables and figures but not `report.md` or `result.json` | All of them; the bundle is written last | AGENTS.md |
| `--demo --input my_proteinGroups.txt` | The demo dataset silently replaced the user's file, so the report described yeast | Refused | — |
| `--contrast "treated,treated"` | Every fold change 0 and every p-value 1, reported as a finished analysis | Refused | — |
| `--fdr 5` or a negative `--s0` | Accepted; `t.ppf(1 - 5/2)` gives NaN and the whole curve becomes NaN, so nothing is ever called and nothing says why | Refused with a message | — |
| A matrix with many missing values | The imputer drew one normal variate per missing cell in a Python loop over every row and column | Vectorised; the run also prints how many values were imputed and what share of the matrix that is | — |
| Any run | The imputation seed was hard-coded (`np.random.seed(42)`, which also reset the global random state) | `--seed`, used for both imputation and permutations and recorded in the report, `result.json` and `commands.sh` | — |
| Any run | `commands.sh` replayed into the same output directory, which the skill then refuses as non-empty | Replays into `$OUTPUT_DIR/replay` | — |

## Still open

- Only log2 transformation: no median centring, VSN or LOESS normalisation, so a run with unequal
  loading between samples is not corrected. The PCA figure is the only place that would show it.
- One contrast per run, two groups only, no covariates, no paired designs, no moderated variance
  (limma/eBayes). With 3 replicates that moderation is what would help most; s0 is a cruder
  substitute.
- The permutation estimate is coarse for small designs: a 3-vs-3 experiment has 18 relabellings, so
  the median of the null is estimated from 18 numbers.
- DIA-NN input is only shaped for a report with `Protein.Ids` and columns ending `.raw`; a
  `pg_matrix.tsv` or a `.d`/`.mzML` naming scheme is not recognised, and precursor-level rows are
  not aggregated. Untested here for want of a real DIA-NN file.
- `--min-valid 2` is a floor, not Perseus's filter (70% valid, or 3 of 4 replicates, in at least one
  group). The gotcha in SKILL.md says so.
- The volcano's y-axis is the raw p-value, as Perseus draws it; a reader may take it for the
  adjusted one.
