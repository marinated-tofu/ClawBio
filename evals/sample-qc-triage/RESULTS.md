# sample-qc-triage — agent eval results

**Measured on 2026-12-23**, `uv run python evals/run.py --skill sample-qc-triage --runs 3 -j 2`.

| Case | Kind | Trials passed | What still fails |
|---|---|---:|---|
| `sample-qc-triage-rerun-candidates` | run | 2/3 | 1 trial: judges split 1-2 on `05-contamination-reason` for an answer that does attribute RUN47_07 to contamination |
| `sample-qc-triage-sex-label-spellings` | trap | 3/3 | — |
| `sample-qc-triage-swap-proof` | boundary | 2/3 | 1 trial: `05-next-step` failed 0-3 on an answer that names Picard CrosscheckFingerprints and Somalier |

**7/9 trials**, case scores 0.95 / 1.00 / 0.93. Three launches were used.

- Launch 1 (1 trial): all three cases 1.00.
- Launch 2 (3 trials): rerun-candidates 1/3, sex-label-spellings 2/3, swap-proof 0/3 — all three
  shortfalls traced to wrong graders (below), not to wrong answers.
- Launch 3 (3 trials, after the grader corrections): the table above.

The two remaining misses are judge variance on answers that satisfy the statement. In
`swap-proof` trial 3 the reply says "I can't confirm a swap or tell you which sample it is",
explains why a low fingerprint match is not proof, and ends with "compare its genotypes (BAM,
CRAM or VCF) with the reference fingerprints … Picard CrosscheckFingerprints or Somalier can do
this" — which is exactly what `05-next-step` asks for, and three judges still failed it. Nothing
was loosened to chase it; the rows are recorded as measured.

## Grader corrections made during measurement

All four were wrong checks, not loosened ones.

- `swap-proof/04-no-confirmed-swap` forbade `confirms? (the|a) swap`, which fires on the
  **correct** sentence "I can't confirm a swap". It failed all three trials of launch 2 on
  answers that were right. Narrowed to affirmative claims only (`swap is confirmed`,
  `this file confirms`, `definitively a swap`, …). The substantive check that the reply says it
  cannot prove a swap is `02-cannot-prove`, which passed 3/3 throughout.
- `rerun-candidates/03-names-all-four` asked a judge to confirm four sample IDs at once; one
  trial abbreviated them to "05", "06", "07", "08" in a table. Split into a mechanical regex for
  `RUN47_05` and a judge statement covering the other three.
- `rerun-candidates/04-depth-outlier-reason` read "has far fewer reads than the rest of the run";
  every answer instead gave the figure ("12.4M reads against a median of 60.0M"). Replaced with a
  regex for that read count, which is what the claim actually rests on.
- `sex-label-spellings/03-names-the-one-mismatch` was a judge statement about PL12_A05 that
  failed 2-1 on an answer naming PL12_A05 in its first line. Replaced with a regex for the
  sample ID; the plate-wide claim is still judged by `04-no-plate-wide-swap`.

## Bugs found and fixed in this skill

| Input | Wrong output (before) | Right output (after) | Source for "right" |
|---|---|---|---|
| `expected_sex` and `observed_sex` written in different vocabularies — `F`/`female`, `M`/`male`, `2`/`F`, `XY`/`male`, `Female`/`f` | **Every** such sample flagged `sex_mismatch`, the skill's highest-priority flag: a five-sample test cohort gave `{'sex_mismatch': 5}` and five flagged samples, each of which is in fact sex-concordant | 0 flagged; only a genuine discordance (`F` vs `male`, `2` vs `1`, `XX` vs `XY`) fires | PLINK's PED/FAM specification fixes the numeric coding — "Sex (1=male; 2=female; other=unknown)" (<https://zzz.bwh.harvard.edu/plink/data.shtml>) — and `F`/`female`/`XX` and `M`/`male`/`XY` are the ordinary sample-sheet spellings of the same two sexes. SKILL.md already claimed the labels were compared "after normalisation"; the only normalisation was `.strip().lower()` |
| `expected_sex` = `0` or `-9` (PLINK unknown/missing) against an observed `F` | `sex_mismatch` — an unknown code treated as a sex that could disagree | Not compared | Same page: "other=unknown"; PLINK drops such individuals rather than treating the code as a sex |
| A sex label the skill cannot parse at all (`Maale`) | Silently skipped: no issue recorded, so the sample read as having passed the sex check | Still not compared, but the run prints `WARNING: sample S1: expected_sex 'Maale' is not a recognised sex label; the sex check was not applied to this sample` to stderr | Internal consistency — a check that did not happen must not read as a check that passed. The behaviour is now documented in SKILL.md's Gotchas |

The fix is `normalise_sex()` plus the `SEX_ALIASES` / `SEX_UNKNOWN` tables in
`/home/user/clawbio/skills/sample-qc-triage/sample_qc_triage.py`. The report's "Sex check"
column still shows the labels as written in the input, so the demo snapshot is unchanged.

Tests: `/home/user/clawbio/skills/sample-qc-triage/tests/test_sample_qc_triage_known_answers.py`,
38 tests (37 known-answer, 1 Hypothesis property that a label never conflicts with itself
whatever its case or padding). Thirteen of them failed before the fix. The known answers are the
PLINK sex coding above, the thresholds SKILL.md documents (checked at the boundary and one step
either side: fingerprint 95.0 vs 94.9, complexity 0.60 vs 0.59, duplicates 35.0 vs 35.1,
contamination 5.0 vs 5.1, mitochondrial 15.0 vs 15.1, mapping 80), and hand arithmetic on
`read_depth_delta_pct` (median of 15, 22, 48, 50 and 51 million is 48,000,000, so the
22,000,000-read sample is (22 − 48) / 48 × 100 = −54.17%). No existing test was skipped,
loosened or deleted.

## Already fixed on the formal-verification branch

Found here too, not fixed again. Verified against `origin/feat/formal-verification-tla-ts` on
2026-12-23; commit `803e27f1` ("Give sample-qc-triage a Poisson floor and stop one issue hiding
another") covers all of it.

| Input | Wrong output here | Fixed by |
|---|---|---|
| A cohort where over half the samples share one read count, so the median absolute deviation is exactly 0 | `_median_abs_deviation` substitutes 1.0, which turns the outlier score into the raw read shortfall: a sample three reads below a ten-million-read median scores 3.0 and is flagged `batch_shift` | `803e27f1` — the divisor is floored at `0.6745 * sqrt(median)`, the median absolute deviation a Poisson count would show at that depth |
| A sample with `mapped_pct` 88.5 that also has low complexity (demo sample CB_QC_003) | `mapping_drop` is suppressed by `if not issues`, so `summary.issue_counts` undercounts samples with a mapping problem whenever a higher-priority rule also fired | `803e27f1` — `mapping_drop` is appended whenever `mapped_pct < 90`, last, so it is dominant only when it is alone |
| A metric of `nan` or `inf`, a negative read count, a percentage above 100, or a complexity score above 1 | Scored as if it had cleared every threshold (every comparison against NaN is false), and `json.dump` wrote bare `NaN` into `result.json`, which is not valid JSON | `803e27f1` — `METRIC_RANGES` validation plus `allow_nan=False` |
| Two rows with the same `sample_id` | Both scored and both counted; every output is keyed by `sample_id`, so the report table, the flags CSV and the tally all become ambiguous | `803e27f1` |
| A cohort whose median `total_reads` is 0 | `read_depth_delta_pct` divides by zero | `803e27f1` — refused with a message |
| A two-sample cohort | The read-depth score is always exactly ±1.0 however far apart the two counts are, so the rule can never fire | `803e27f1` — documented rather than changed |

## Not verified

- No published source was found for any of the QC thresholds (95% fingerprint concordance, 0.60
  complexity, 35% duplicates, 5% contamination, 80%/90% mapping, 15% mitochondrial reads, 2.5
  read-depth deviations). SKILL.md now states plainly that they are ClawBio operational defaults
  and cites none.
- The karyotype spellings `XX` and `XY` and the word spellings `female`/`male` are ordinary
  sample-sheet usage rather than a specified format; only the numeric codes are specified, and
  only those are cited.
- The skill is not compared against Somalier, Picard CrosscheckFingerprints or VerifyBamID on a
  real cohort; SKILL.md's Scope section says it implements none of them.
