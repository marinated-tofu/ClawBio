# affinity-proteomics agent evals

Measured 2026-12-23. Three launches: launch 1 one trial per case, launch 2 three trials per case,
launch 3 three trials of `below-lod-trap` after the skill change described below. Inputs are
synthetic Olink NPX files written by each case's scaffold; no network, no real sample.

| Case | Kind | Trials passed | What still fails and why |
|---|---|---|---|
| affinity-proteomics-olink-two-group | run | 3/3 (launch 2) | — |
| affinity-proteomics-below-lod-trap | trap | 3/3 (launch 3) — 2/3 in launch 2 | — |
| affinity-proteomics-rank-test-floor | boundary | 3/3 (launch 2) | — |

The one failure in launch 2 was the skill, not the grader. In that trial the reply quoted BKGD's
fold change without mentioning the limit of detection at all. The flag existed, but only in
`report.md`: `result.json` carried neither the per-protein `pct_above_lod` in `top_10` nor any
caution line, so an agent that read the JSON and not the report could miss it. Both are now in
`result.json`, and `chat_summary_lines` carries an explicit caution naming the flagged proteins. No
check was loosened; the graders are unchanged between launches 2 and 3.

Expected values come from outside the code: SciPy's Welch t-test and Mann-Whitney U and
statsmodels' `fdr_bh` as independent implementations of the statistics, the combinatorial floor
`2 / C(n1+n2, n1)` on the two-sided rank-test p-value, the shifts written into each synthetic file,
and the Olink NPX column conventions documented for `OlinkAnalyze::read_NPX` and `clean_npx`.

## Bugs found and fixed

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| `--fdr 0.01` or `--fdr 0.2` | The flag was never passed to `multipletests` and `significant` was compared against a hard-coded 0.05, so every threshold selected the same proteins | The threshold the caller asked for decides both the correction's alpha and the call set | `statsmodels.stats.multitest.multipletests(alpha=...)`; Benjamini & Hochberg 1995 |
| `--fdr 0.01 --fc 0.5` | `report.md` and the volcano axes still said "p < 0.05 and |log2FC| >= 0.25" | Both state the run's own thresholds | — |
| An NPX file with an assay-level warning column (`AssayQC`/`Assay_Warning`) | Ignored: a measurement Olink flagged on that plate went into the statistics as if it were clean | The flagged measurements are dropped and counted; the sample is kept | OlinkAnalyze `clean_npx` has separate `remove_qc_warning` and `remove_assay_warning` switches |
| An assay whose measurements are nearly all below its LOD | A fold change like any other, with nothing to say it was a difference between two sets of background readings | `pct_above_lod` per assay, a `mostly_below_lod` column, a count in `result.json`, a caution in `chat_summary_lines`, and a line in the report | OlinkAnalyze LOD vignette (which keeps below-LOD values; this skill keeps them too and only flags them) |
| An assay whose LOD differs between plates | Only the first row's LOD was used for every measurement of that assay | Each measurement is compared with its own row's LOD, and `lod_varies_by_plate` records the case | OlinkAnalyze `olink_lod` writes LOD per assay and plate |
| A protein with fewer than three values in a group | Dropped silently, so a panel of 40 could report "40 proteins tested" while testing 31 | Counted in `proteins_not_tested` with a per-protein detail list | — |
| Metadata with no `SampleID` column | `KeyError: 'SampleID'` from inside pandas | A message naming the column and listing the ones the file has | — |
| Metadata listing a sample twice | The duplicate silently won | Refused, naming the ids | — |
| NPX samples with no metadata row | Dropped with no trace | Counted in `samples_without_metadata` | — |
| `--test wilcoxon` with 3 against 3 | "0 significant proteins", with nothing to say no protein could ever have been called | A warning giving the smallest reachable p-value (`2 / C(6,3)` = 0.1) and the advice to use the t-test or more samples | the two-sided Mann-Whitney null distribution |
| `--demo --input my.csv` | The demo silently won, so the user got synthetic results for their own file | Refused | — |
| `--contrast "Case,Case"`, `--fdr 5` | Accepted; the first compared a group with itself | Refused with the reason | — |
| Any run | `commands.sh` held this machine's absolute checkout path, so the bundle could not be replayed elsewhere | Portable bundle via `clawbio.common.reproducibility`; a test runs the generated script and compares the result | AGENTS.md, "Paths in outputs" |

## Still open

- The SomaScan path is untested here: `somadata` is not installed in this environment, so its six
  tests skip and no eval case exercises `--platform somascan`. Everything measured above is Olink.
- No covariate adjustment: age, sex, BMI, plate and collection batch are not modelled, so a call can
  reflect any of them. The report says so; the skill cannot correct for it.
- The 50% LOD flag and the three-values-per-group minimum are this skill's own choices. They are
  labelled as such rather than attributed to a vendor threshold.
- Olink's own intensity or plate normalisation is not applied or checked: the skill analyses the NPX
  values as exported.
- The demo file's "truly different" proteins cannot be verified from the repository: there is no
  generator, only the committed CSV. The SKILL.md now describes the six called proteins as what the
  synthetic file was built to separate rather than as a recovered ground truth.
