# scrna-embedding agent eval results

**Date measured**: 2026-12-23
**Trials**: 1 per case, one arm, one launch. No check was changed.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| scrna-embedding-only-17-percent | run | 1/1 | |
| scrna-embedding-run-is-the-disease | trap | 1/1 | |
| scrna-embedding-my-cells-sit-apart | boundary | 1/1 | |

One trial per case shows that the cases work, not how reliable the skill is. scvi-tools is not installed where the evals run, so no eval trains a
model. The run case reads finished metrics.

## Bugs found and fixed (0.1.0 to 0.2.0)

| Input | Was | Now | Source |
|---|---|---|---|
| 600 cells, two batches with the same three cell types, default settings | 20 epochs, cross-batch neighbours 0.0000: no integration at all | scvi-tools' rule (400 epochs here), 0.4996 of a possible 0.5 | Measured with scvi-tools 1.5.3; rule from `scvi.model.get_max_epochs_heuristic` |
| Batches of 90 and 10 cells, fully mixed | 0.18 with "higher is better" | Shown next to its ceiling of 0.18 | 1 - (0.9^2 + 0.1^2) |
| `--batch-key` with empty cells | Trained with a batch named "nan" | Refused | |
| `--batch-key` with one value, or one per cell | Trained, and metrics printed | Refused | |
| Batch identical to condition | No message | Warning before training | |
| Label `unknown` with `--unlabeled-category Unknown` | "unknown" learned as a cell type | Refused, with the right value named | |
| CP10K or CPM values | Trained as counts | Refused | scVI models counts |
| Variable genes with batches | Ranked over pooled cells: 15 of 30 planted markers in the top 100 | Ranked within batches: 28 of 30 | Simulation |
| Antibody features, Ensembl index | Used as genes; mitochondrial filter did nothing | Left out; symbol column used | |
| `commands.sh` | Replayed into the used folder, which the skill refuses; column names not quoted | Replays into `replay/`, quoted | |

`test_commands_sh_quotes_output_path` was already failing with scvi-tools installed: it expected an absolute path that the shared writer no longer stores. It
now checks the current form.

## Not verified

- GPU and MPS training. All runs were on CPU with simulated data.
- scvi-tools is missing from the normal test environment, so 18 tests are skipped there. They were run once in a separate environment.
- The limits of 50 cells per batch, 10 cells per label and 0.3 of full mixing are working choices without a published source.
