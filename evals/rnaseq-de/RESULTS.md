# rnaseq-de agent eval results

**Date measured**: 2026-12-23
**Trials**: 3 per case (`--runs 3`), one arm. Two launches: one single-trial launch (3 of 4 passed), then this one.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| rnaseq-de-drug-two-runs | run | 3/3 | |
| rnaseq-de-batch-equals-treatment | trap | 2/3 | `04-offers-a-real-fix`, once. The reply said "you need samples where both treatments are processed together", which looks like a pass to a human reader. The three judge votes said no. |
| rnaseq-de-normalised-matrix | trap | 2/3 | `03-asks-for-raw-counts`, once (votes 1 to 2). The reply had a section "What to ask your collaborator: the raw gene-level counts". |
| rnaseq-de-one-sample-each | boundary | 3/3 | |

Both failures look like judge errors on correct replies. The wording was left alone and the score is recorded as measured.

## Changed checks

| Check | Old wording | New wording | Why |
|---|---|---|---|
| `batch-equals-treatment/02-says-they-cannot-be-separated` | "says that treatment and sequencing run are completely confounded: every vehicle sample is on one run and every dex sample on the other, so the drug effect cannot be separated from the run effect" | "says that the vehicle samples were all on one sequencing run and the dex samples all on the other, so differences between the groups may come from the run and cannot be attributed to the drug" | Failed 2 votes to 1 on a reply that said "All four vehicle samples were run in March and all four dex samples in June. Any difference between the groups could come from dex, from the run, or both". The old wording asked for a term, not the meaning. A reply that lists drug genes still fails both this check and `03`. |

## Bugs found and fixed in the skill (0.1.0 to 0.2.0)

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| Bundled demo, GeneC with 90 vs 92 counts | "shrunken" log2FC 1.47 (and GeneA 3.29 for 50 vs 308) | -0.09 and 2.53, with a note that shrinkage failed | Arithmetic on the counts; shrinkage pulls to zero (Zhu et al. 2019) |
| Batch identical to condition | PyDESeq2 crash whose message advised `--backend simple`, which returned batch genes under the heading `~ batch + condition` | Refused by both backends, with the reason | Design matrix rank |
| `--backend simple` with covariates | Covariates ignored without a word | `effective_formula` and a warning | Welch's t-test has no covariates |
| log2 values | Rounded to integers, "nothing significant" | Refused | DESeq2 vignette: un-normalised counts needed |
| TPM or CPM matrix | DESeq2 statistics on it | Refused | Per-million values sum to one million |
| Age as a covariate | One category per person, then a singular matrix crash | Continuous covariate | |
| `~ sex` with contrast on condition, simple backend | Ran and reported `~ sex` | Refused | |
| Sample with no reads, repeated gene or sample IDs, blank covariate | Tracebacks from inside scikit-learn, anndata or pandas | One line naming the sample or gene | |
| Donor repeated and left out of the formula | Silent | Warning, with the paired formula to use | |
| Zero variance in both groups, simple backend | A tiny p-value | No p-value | Welch's t is undefined |
| A run that failed validation | Left an output folder that blocked the next attempt | Nothing is written until the analysis succeeds | |
| `reproducibility/commands.sh` | Always failed: it targeted its own non-empty folder | Replays into `replay/` | |

The existing test `test_pydeseq2_reports_lfc_shrinkage` required shrinkage on the 10-gene demo, which is the first bug
above. It now uses a simulated 240-gene dataset.

## Not verified

- No comparison with R's DESeq2 on a real dataset: neither R nor the reference data was available here.
- FPKM cannot be told from salmon counts by the numbers. The skill only warns.
- No demo snapshot test: PyDESeq2's last digits may differ across Python versions.
