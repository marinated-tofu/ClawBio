# scrna-embedding-audit agent eval results

**Date measured**: 2026-12-23
**Trials**: 1 per case, one arm, one launch. No check was changed.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| scrna-embedding-audit-did-we-lose-anything | run | 1/1 | |
| scrna-embedding-audit-scvi-beats-pca | trap | 1/1 | |
| scrna-embedding-audit-sort-the-patients | boundary | 1/1 | |

One trial per case shows that the cases work, not how reliable the skill is.

## Bugs found, not fixed

The Python files belong to someone else at the moment, so they were not edited. Each bug has an expected-failure test. SKILL.md 0.2.0 tells the agent what to check first.

| Input | Now | Should be |
|---|---|---|
| `--exclude-labels doublet` when the label is `Doublet` | All 240 cells scored, no warning | Warning or error |
| A batch of one cell, with more genes than `--n-top-hvg` | `IndexError` traceback from scanpy | Clear error, or gene selection without that batch |
| `--batch-key` with one value per cell | Scored, no warning | Warning or error |
| Labels with the text `nan` or empty text | Count as a cell type | Dropped or reported |
| Counts normalised to 10,000 and rounded | Accepted, normalised a second time | Refused or reported (shared loader) |
| Any input file | `report.md` shows the full path | File name only |

## A reading trap, not a bug

An embedding without any difference between two cell types scored **higher** than PCA on `silhouette_label` (0.63 against 0.56) and `isolated_labels` (the same number), while cLISI (0.70 against 0.97) and
transfer accuracy (0.64 against 1.00) were lower. It had 5 dimensions against 50. The printed summary "higher on 2 of 5" hides this. SKILL.md now says to read the neighbour metrics first, and a test
keeps the example true. `nmi_kmeans` and `ari_kmeans` were "not separable" in this example although ARI was 0.50 against 1.00, because KMeans is unstable across half-samples.

## Sources and limits

- Expected values for silhouette, BRAS, ARI, NMI and transfer accuracy are worked out by hand from their definitions (see the tests).
- LISI is compared only with the upstream fixture and its limits, not with a hand calculation.
- No real embedding from scVI or a foundation model was scored here. All inputs are simulated.
