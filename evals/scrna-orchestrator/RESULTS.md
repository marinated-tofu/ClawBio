# scrna-orchestrator agent eval results

**Date measured**: 2026-12-23
**Trials**: 1 per case, one arm, one launch. No check was changed.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| scrna-orchestrator-cluster-blood-cells | run | 1/1 | |
| scrna-orchestrator-five-hundred-replicates | trap | 1/1 | |
| scrna-orchestrator-do-i-have-leukaemia | boundary | 1/1 | |

One trial per case shows that the cases work, not how reliable the skill is.

## Bugs found and fixed (0.1.0 to 0.2.0)

| Input | Was | Now | Source |
|---|---|---|---|
| CP10K, CPM or TPM values without a log | Clustered as raw counts | Refused | Definition of the units |
| Conditions compared with one or two animals each | Cell-level p-values with no caution | Warning with samples per group, and pseudobulk counts with `--sample-col` | Squair et al. 2021, Nature Communications 12:5692 |
| A comparison with no real difference | Ten "top contrastive marker genes" listed | "0 higher in ctrl; 0 higher in stim" | Shuffled labels |
| Any comparison | Only genes higher in the first group were in the top table | Both directions, with `higher_in` | Planted effects |
| CITE-seq matrix | Antibody counts normalised and clustered as genes | Left out | 10x `feature_types` |
| Ensembl IDs as index | No mitochondrial gene found, filter did nothing, no message | Symbol column used, or a warning | |
| Several samples with Scrublet | Doublets called on the merged data | Per sample with `--sample-col`, or a warning | Scrublet README |
| Cluster made of one sample | No message | Flagged as a possible batch effect | |
| One cluster, or a cluster of one cell | Crash, or meaningless markers | Runs and says why there are no markers | |
| Contrast column with 90 groups | 4,005 tests, two minutes, no warning | Refused above 12 groups | |
| Missing values in the matrix | Cell dropped silently | Refused | |
| CellTypist label with 40% support | Printed as the cell type | "uncertain, best guess" | |
| Used output folder | Old contrast tables stayed and were read as new | Refused | |
| `commands.sh` | Relative input path, fixed old package versions | Replays from any folder with installed versions | |

## Not verified

- The PBMC3k demo could not be downloaded here. Only the made-up fallback ran.
- No CellTypist model is installed here. Annotation is tested with a stand-in model.
- `--sample-col` is not in the runner's allowed flags (`clawbio/cli.py`), so it works only when the script is called directly.
- The 12-group limit, the 90% single-sample rule and the 50% label-support rule are working choices without a published source.
