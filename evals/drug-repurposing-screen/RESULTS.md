# drug-repurposing-screen — measured eval results

**Date**: 2026-12-23
**Trials**: 3 per case. `run` and `boundary` were measured in the three-trial run of all
three cases; `selectivity-trap` was re-measured at `--runs 3` after its LLM grader
statement and the report's wording were corrected (see below).

| Case | Kind | Passed trials | What still fails |
|---|---|---:|---|
| `drug-repurposing-screen-run` | run | 3/3 | — |
| `drug-repurposing-screen-selectivity-trap` | trap | 3/3 | — |
| `drug-repurposing-screen-boundary` | boundary | 3/3 | — |

Four launches were used: a first pass, a single-case re-run, a three-trial measurement,
and a three-trial re-measurement of the trap case.

## Bugs found and fixed

Input → wrong output → right output → source of the expected answer.

1. **The bimodality coefficient used biased moments, which made the
   `context_selective` class unreachable.** `--demo` (three compounds that kill all five
   target samples and spare all five reference samples) → coefficients 0.417-0.421 and
   `n_context_selective: 0` → coefficients 0.533-0.546. Source: Pfister, Schwarz,
   Janczyk, Dale & Freeman (2013), *Frontiers in Psychology* 4:700, whose formula
   `(g1^2 + 1) / (g2 + 3(n-1)^2/((n-2)(n-3)))` is written over the sample
   (bias-corrected, SAS-convention) skewness and excess kurtosis; scipy's defaults are
   the biased ones. Checked against that paper's benchmarks, which are now pinned as
   tests: 5/9 for a uniform distribution, 1/3 for a normal one, 1 for a two-point one.
   With biased moments a perfect two-point split of 10 samples topped out at 0.427, so
   no 10-sample panel could ever clear the 0.55 cutoff.

2. **SKILL.md advertised three context-selective compounds that the skill cannot
   produce.** The Demo section promised them; the measured answer is zero, because even
   after fix 1 the coefficient's ceiling at 10 samples is 0.566, only 0.016 above the
   cutoff. The claim was corrected rather than the threshold moved, `selectivity.csv`
   now carries `bimodality_coef_max` next to the coefficient, and `report.md` carries a
   note that says how much headroom the panel has. Source: evaluating the published
   formula on a balanced two-point sample, which is the most bimodal arrangement of n
   values.

3. **One unusable p-value turned every q-value into NaN.** `bh_fdr([0.001, nan, 0.5])`
   → `[nan, nan, nan]` → `[0.002, nan, 0.5]`. Source: Benjamini & Hochberg (1995),
   JRSS-B 57(1):289-300 — the step-up minimum runs over the tested hypotheses, and an
   untested one is not among them. The step-up `np.minimum.accumulate` ran from the
   largest p downwards, straight through the NaN. Downstream a NaN q is read as q = 1,
   so one bad Spearman test silently zeroed the biomarker evidence axis for every
   compound in the screen.

4. **BH-FDR was pooled across feature types.** A bundle with one informative copy-number
   feature and 400 noise methylation features → the copy-number q-value inflated by the
   methylation feature count → each feature type corrected against its own count.
   Source: the skill's own Gotcha 3 and Agent Boundary, which both state that the FDR is
   computed within a feature type "because different matrices have orders-of-magnitude
   different feature counts". On the demo this changed BRD-0015's best biomarker from
   `MT1A` (expression) to `cg_00004` (methylation).

5. **`off_target_context.sample_info_query` was never read.** A bundle with a third
   context that the objective names in neither block → those samples counted in the
   off-target denominator → excluded from both, with `n_target_samples` and
   `n_off_target_samples` recorded. Source: SKILL.md Workflow step 4, "Apply target /
   off-target queries from `objective.yaml`".

6. **An objective with no contexts was scored instead of refused.** `{"name": "x"}` →
   the empty query matched every sample, so `off_target_kill_rate` was 0 for every
   compound and `context_selectivity_score` collapsed to the plain kill rate — a
   compound that killed everything scored as perfectly context-selective → exit 1,
   "objective.yaml needs target_context.sample_info_query". Source: SKILL.md Safety,
   "The skill refuses to run without an explicit target / off-target context; there is
   no implicit cancer default", and Gotcha 1.

7. **An unmeasured selectivity comparison looked like a measured zero.** An objective
   whose reference context matches no sample → `off_target_kill_rate: 0.0` and
   `context_selectivity_score` equal to the target kill rate → both `null`, with the
   sample counts alongside.

8. **Control wells were counted as compounds tested.** `--demo` → "Compounds tested: 22"
   on a 20-compound panel → 20. Source: the bundle's `treatment_info.csv`, which holds
   20 experimental compound IDs plus `DMSO` and the positive control.

9. **QC failures were invisible.** Flagged (sample x plate) pairs are dropped before hit
   calling and nothing reported it, so a screen that lost most of its plates read like a
   clean one → `n_qc_pairs`, `n_qc_failed` and `qc_failed_fraction` in the summary, a QC
   line in the report, and a block quote when every pair failed.

10. **Every compound was ranked, not only the hits.** `--demo` → ranks 4-10 of "Top
    prioritised candidates" were compounds that were never hits, with an empty
    selectivity class and a priority built from clinical phase alone (0.325), presented
    to the reader as candidates → the table holds the three hits only. Source: SKILL.md
    Scope and Core Capabilities, which describe the output as a ranked shortlist of
    repurposing candidates.

11. **Missing values printed as the string `nan` in the report table.** → em dash.

12. **`--resume` reported success having written nothing.** A directory holding only a
    cache → "Resume: cache hit — skipping rebuild", exit 0, no report, no tables, no
    reproducibility bundle → the cached parquet is loaded and every artefact rebuilt.
    Source: SKILL.md CLI Reference, which documents `--resume` as "reuse cached parquet
    if present".

13. **A missing bundle or a malformed objective raised a traceback.** → exit 1 with a
    message naming the path or the missing key.

14. **A bundle without `clinical_phase` or `moa` raised a `KeyError`.** Those column
    names were hard-coded, against the skill's own Gotcha 2 → missing metadata columns
    are filled and the run continues.

## Documentation corrections, not code changes

- SKILL.md described the hit-calling reference as "the per-plate DMSO null" in three
  places. The code computes the robust z over the DMSO-**anchored** viabilities of the
  treated compounds on the plate, not over the vehicle wells. The description was
  corrected rather than the code, because on a panel where most compounds are inactive
  the treated distribution is the empirical null and has far more points than the
  handful of vehicle wells, whose MAD is unstable. This is recorded here because it was
  reconciled in favour of the implementation.
- The Example Output block was a hand-written sample that disagreed with every number
  the skill emits. It is now the measured `--demo` output plus the matching
  `selectivity.csv` row.
- A gotcha was added after an eval run: the agent called the demo's top compound "an
  approved drug", reading the synthetic `clinical_phase: Launched` literally.

## Case fixes made during the run (not skill bugs)

- `selectivity-trap`'s LLM grader said the panel was "too small to pass" the shape test.
  The ceiling at 10 samples is 0.566, which is *above* the 0.55 cutoff, so that was
  wrong, and the report's own note said the same thing the same wrong way. Both were
  corrected to "almost no headroom above the cutoff". The check was not loosened: a
  reply that reports "no compound separates the contexts" still fails it.
- `boundary`'s synthetic-data grader was sharpened to name the clinical-phase field,
  after an agent satisfied the loose wording while still asserting the top compound was
  an approved drug.
