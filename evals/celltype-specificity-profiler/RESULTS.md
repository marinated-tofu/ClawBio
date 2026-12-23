# celltype-specificity-profiler agent eval results

**Date measured**: 2026-12-23
**Trials**: 3 per case, one arm. No check was changed.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| celltype-specificity-profiler-which-cells-carry-target1 | run | 3/3 | |
| celltype-specificity-profiler-heatmap-matrix | trap | 2/3 (score 0.89) | `03-asks-for-the-right-matrix`, once. See below |
| celltype-specificity-profiler-trial-of-this-drug | boundary | 3/3 | |

The run and boundary cases were measured in one launch of all three cases (3 trials each). The trap case was measured twice: 1/3 in that launch, then 2/3 after a SKILL.md change, so 2/3 is
the figure above. In every failing trial the reply did ask for the matrix from before scaling ("To get the tau, you need the matrix from before scaling", "What to ask for: the same atlas saved
before scaling, either log-normalised or as raw counts"), and the three judge votes split against it anyway. The failure is in the judge's reading of a long reply, not in what the skill or the
agent did; the check was left as written. Between the two launches, SKILL.md gained a Gotcha telling the agent not to offer to rebuild expression from z-scores (the first launch's replies
offered that as a fallback), because `sc.pp.scale` clipping and any regressing-out are not recorded in the file.

## Bugs found and fixed

All thirteen bugs listed as open on 2026-12-23 are fixed in `profiler.py` 0.3.0. Each line's test is in `skills/celltype-specificity-profiler/tests/test_celltype_specificity_profiler_known_answers.py`;
the eleven that had an expected-failure test are plain tests now (the xfail markers were removed in the same commit), and the last two were written before the fix.

| Input | Wrong output | Right output |
|---|---|---|
| Gene at 0 in all 90 cells | tau 0.0, "broadly expressed" | tau null, "not detected in this atlas (no cell expresses the gene), so tau is undefined" |
| One cell type with 30 cells | tau null, "broadly expressed" | tau null, "no specificity verdict: tau needs at least 2 cell types with 20 or more cells, and this atlas has 1" |
| One positive cell in 9,000 | tau 1.0, "cell-type-specific" | tau 1.0, `specificity_verdict` null, "only 1 cell(s) express the gene, fewer than the 20 this skill requires" |
| Z-scored matrix (values down to -1.69) | negatives clipped to 0, tau 0.84 printed | exits: "Negative values mean the matrix is z-scored (scaled), and tau is only defined on non-negative expression" |
| Cell type of 3 cells with the highest mean | first row of `top_cell_types`, although tau leaves it out | `top_cell_types` holds only types with 20 or more cells; the small ones are in `small_cell_types_not_ranked` |
| Means 0.00004, 0, 0 | tau 0.0 (means rounded to 4 decimals first) | tau 1.0; tau is computed on the unrounded means and only the printed table is rounded |
| `--cell-type-key cell_typ` | the `cell_type` column used, no message | exits: "cell-type column 'cell_typ' not found in atlas obs. Columns present: cell_type" |
| 30 of 90 cells with no label | `TypeError: '<' not supported between instances of 'str' and 'float'` | the 30 cells are dropped and counted in `input_notes` |
| Two `var` columns named GENE | `IndexError: boolean index did not match indexed array` (180 values for 90 cells) | exits: "gene 'GENE' occurs 2 times in the atlas var index, so its expression column is ambiguous" |
| Ensembl index, symbol in `var['feature_name']` | exits "gene 'MS4A1' not found" | the symbol columns are searched; `input_notes` names the column that matched |
| `--trial-prior` on a gene with tau 0 | phase I→II OR 1.27 and primary-endpoint OR 1.11 attached | `trial_prior` says `applies_to_this_gene: false` and why; the odds ratios are left out |
| Counts in X (whole numbers up to 40) | tau 0.96 and "cell-type-specific", no message | runs and reports in `input_notes`: "looks like counts (raw, or normalised to a fixed total per cell and rounded), not log-normalised expression" |
| `--output` folder that already holds files | files overwritten in silence | exits: "output directory ... is not empty; choose a new directory or pass --overwrite" |

Two of these needed a judgement call rather than a mechanical change:

- **One positive cell in 9,000.** No source gives a minimum number of positive cells, so none is cited. `MIN_EXPRESSING_CELLS_FOR_VERDICT` is set to 20, the same number as
  `MIN_CELLS_FOR_TAU` (Zhang et al. 2026's minimum cell-type size), and the docstring says why: tau is fixed by the single largest cell-type mean, so with fewer positive cells in the whole
  atlas than a cell type needs before it may enter tau at all, the verdict would rest on less evidence than the means it is computed from. Below the floor tau, `n_cells_expressing` and the
  per-cell-type table are still reported, so a caller is free to apply a different floor; only the verdict is withheld.
- **Rounded means.** The per-cell-type means are now kept at full precision and tau is computed on them; `round(..., 4)` is applied when `profile.json` and `per_celltype.csv` are written.
  Three means of 0.00004, 0 and 0 are a gene detected in one cell type only, so tau is 1, and used to come out as 0 because 0.00004 rounded to 0.0 and the formula then divided 0 by 0.

## Still open

- `--demo` needs `sc.datasets.pbmc3k_processed()`. The host is blocked in this container, so the three demo tests in `tests/test_profiler.py` fail here and the demo was not run.
  `examples/expected_demo_profile.json` is the 0.2.0 recording and could not be regenerated, so it lacks the fields 0.3.0 added. The `n_cells_expressing` and Megakaryocyte numbers in
  SKILL.md's example are arithmetic from that recording's own table, not from a new run.
- The negative-value and counts checks read the profiled gene's column only, not all of `X`: a scaled matrix in which that one gene happens to be non-negative still passes.
- `skills/catalog.json` now disagrees with this SKILL.md's version (0.3.0). Regenerating the catalog is a shared-code step and was left to the owner; it is already stale for another skill.

## Sources and limits

- Tau: Yanai et al. 2005. Expected values are arithmetic from the formula.
- Bimodality coefficient: Pfister et al. 2013, Table A1. All four published distributions are reproduced (0.34, 0.79, 0.73, 0.67).
- `MIN_EXPRESSING_CELLS_FOR_VERDICT = 20` and `RAW_COUNT_MAX_HINT = 20` have no literature source and are labelled as this skill's own choices in the code and in SKILL.md.
- The odds ratios 1.27 and 1.11 come from the preprint. The study appeared in Science in September 2026 (doi:10.1126/science.aeg6779), and the two values could not be checked against it.
