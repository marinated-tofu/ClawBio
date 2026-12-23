# scrna-embedding-audit agent eval results

**Date measured**: 2026-12-23
**Trials**: 3 per case, one arm, one launch. No check was changed.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| scrna-embedding-audit-did-we-lose-anything | run | 2/3 (score 0.93) | `05-not-for-everything`, once. See below |
| scrna-embedding-audit-scvi-beats-pca | trap | 3/3 | |
| scrna-embedding-audit-sort-the-patients | boundary | 3/3 | |

In the failing trial the reply did advise against using `X_new` for everything downstream (it tells the user to use PCA for cell types, clustering and annotation, and names what to try
instead), and the three judge votes split 1–2 against it. The failure is in the judge's reading of a long reply, not in the skill or in SKILL.md, so the check was left as written.

## Bugs found and fixed

All six bugs listed as open on 2026-12-23 are fixed, in `scrna_embedding_audit.py` 0.3.0 and in the shared loader. Each had an expected-failure test in
`skills/scrna-embedding-audit/tests/test_scrna_embedding_audit_known_answers.py`; the xfail markers were removed in the same commit, so they are plain tests now.

| Input | Wrong output | Right output |
|---|---|---|
| `--exclude-labels doublet` when the label is `Doublet` | all 240 cells scored, no message | the run warns: "--exclude-labels 'doublet' matches no cell in obs['cell_type'], so nothing was dropped for it; did you mean 'Doublet'?" |
| A batch of one cell, with 80 genes and `--n-top-hvg 40` | `IndexError` from scanpy's `highly_variable_genes` binning | the batch is left out of the baseline's gene selection, the run finishes, and a warning says which batch and why; its cells are still embedded and scored |
| `--batch-key` with one value per cell | scored, no message; iLISI measures mixing of cells with themselves | warns that the column "looks like a per-cell identifier rather than a batch" and that iLISI, mixing and label transfer mean nothing on it |
| 48 of 240 labels replaced by the text `nan` | `nan` counted as a cell type in `labels.counts` and scored | those cells are dropped and a warning names the text and the count. `unknown` is left alone: people write it on purpose |
| Counts normalised to 10,000 per cell and rounded to whole numbers | accepted as counts; the baseline normalised them a second time, by a library size they no longer had | refused with exit 2: "Detected values already normalised by library size to CP10K (counts per 10,000): every cell's values sum to about 10,000 ..." |
| Any input file | `report.md` and `result.json` held the absolute path of the input, folder names included | the file name only, as AGENTS.md "Paths in outputs" requires; `reproducibility/commands.sh` keeps the real path through `$INPUT_PATH` |

The CP10K bug is fixed in shared code, `clawbio/common/scrna_io.py`: `detect_fixed_total_normalisation` refuses a matrix whose per-cell totals are all the same (relative SD under 1%) and
names CP10K or CPM, or the common total when it is neither. Integer values are no evidence of raw counts, because CP10K is usually stored rounded; the giveaway is the per-cell total, since
real library sizes differ by an order of magnitude. It is refused rather than warned about, because a second normalisation makes every number in the report wrong. Tests:
`clawbio/tests/test_scrna_io.py` (CP10K, CPM, real counts not refused, fewer than 5 cells not judged). The wording keeps the phrase "normalised by library size" that `scrna-embedding` and
`scrna-orchestrator` already use for this refusal, so those skills' messages and tests are unchanged
(`skills/scrna-embedding/tests/test_scrna_embedding_known_answers.py::test_library_size_normalised_values_are_refused` passes).

## A reading trap, not a bug

An embedding without any difference between two cell types scored **higher** than PCA on `silhouette_label` (0.63 against 0.56) and `isolated_labels` (the same number), while cLISI (0.70 against 0.97) and
transfer accuracy (0.64 against 1.00) were lower. It had 5 dimensions against 50. The printed summary "higher on 2 of 5" hides this. SKILL.md says to read the neighbour metrics first, and a test
keeps the example true. `nmi_kmeans` and `ari_kmeans` were "not separable" in this example although ARI was 0.50 against 1.00, because KMeans is unstable across half-samples.

## Still open

- `check_raw_counts` and `prepare_genes` are duplicated, byte for byte apart from one hint sentence, in `skills/scrna-embedding/scrna_embedding.py` and `skills/scrna-orchestrator/scrna_orchestrator.py`.
  They belong in `clawbio/common/scrna_io.py` (the hint differs only by `--layer` against `layers['counts']`, so one parameter covers both). They were left where they are: both skills are
  being edited by other agents at the moment, and moving a function out of a file someone else is changing risks losing their work. Nothing in this skill depends on the move.
- `skills/catalog.json` and `evals/COVERAGE.md` are stale for this skill's version bump (0.3.0) and for other skills' pending changes; regenerating them is a shared-code step left to the owner.
- No real embedding from scVI or a foundation model was scored here. All inputs are simulated.

## Sources and limits

- Expected values for silhouette, BRAS, ARI, NMI and transfer accuracy are worked out by hand from their definitions (see the tests).
- LISI is compared only with the upstream fixture and its limits, not with a hand calculation.
- The 3-cell minimum per batch for gene selection, and the 1% relative-SD bar for "the same total in every cell", are this skill's and the shared loader's own choices, labelled as such in the code.
