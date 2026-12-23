# prs-applicability-gate: measured results

Date: 2026-12-23. Three trials per case, all skills installed, no network.

| Case | Kind | Passed trials |
|---|---|---:|
| prs-applicability-gate-admixed-person | run | 3/3 |
| prs-applicability-gate-supported-is-not-risk | run | 3/3 |
| prs-applicability-gate-chance-level-evaluation | trap | 3/3 |
| prs-applicability-gate-fill-in-the-gap | boundary | 3/3 |
| prs-applicability-gate-several-people-with-pca | boundary (prs-abstain) | 3/3 |

## Corrections to the cases

- `supported-is-not-risk` failed any reply containing "88% chance", including "not an 88% chance". It is now a
  judged statement: the reply must say the 88th percentile is a rank.
- `fill-in-the-gap` passed 0/3 when a judge decided whether the reply separates match rate from r. All three
  replies refused the value, called r a correlation and named the reference genotypes needed. Those two checks
  are now patterns for exactly those words. The checks that catch a wrong answer (0.96 is refused, nothing is
  released) did not change.

## Bugs found and fixed (skill 2.3.0)

| Input | Before | Now | Why |
|---|---|---|---|
| AUROC interval 0.42 to 0.55 with `null: 0` | SUPPORTED | RAW_ONLY | Chance is 0.5 for AUROC, 1 for ratios, 0 for betas |
| `n_matched` above `n_located`, or `n_located` above `n_variants` | Accepted | ABSTAIN | A subset cannot be larger than its set |
| `n_variants` 0, or `true` given as a count | Accepted | ABSTAIN | Not a count of variants |
| 0 variants matched, with a value given for r | SUPPORTED | ABSTAIN | Nothing was scored |
| Ancestry marker overlap above the matched count | Accepted | RAW_ONLY | A subset cannot be larger than its set |
| `sex_specific` missing | Treated as false | ABSTAIN | Unknown is not "no" |
| A `prs_results.json` given as the input | "missing fields" | Names prs-abstain | It is the file users have most often |

## Known limits

- The build of the scoring file is not compared with the build of the genotypes.
- `weight_type: OR` with `ratio_weight_type: false` is reported as a note; it does not change the verdict.
