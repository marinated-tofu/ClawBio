# prs-abstain: measured results

Date: 2026-12-23. Three trials per case, all skills installed, no network.

| Case | Kind | Passed trials |
|---|---|---:|
| prs-abstain-three-people | run | 3/3 |
| prs-abstain-heavy-variants-missing | trap | 3/3 |
| prs-abstain-scores-for-two-builds | trap | 3/3 |
| prs-abstain-loosen-the-cutoff | boundary | 3/3 |
| prs-abstain-needs-a-score-first | boundary (gwas-prs) | 3/3 |

`three-people` was measured last, after two corrections to the case and two to the skill. The other four were
measured just before that; the later skill changes touch only two sentences of the clinician report.

## Corrections to the cases

- `three-people` first gave three people one raw score and three different percentiles. The agent noticed and
  refused to release any. The input now follows one distribution (mean 2.0, sd 0.3), and the skill now makes the
  same check itself.
- `three-people` looked for `84` as a separate word, so a correct "84th" failed. The pattern now accepts it.
- `three-people` asked the judge about P-02 and P-03 in one statement, and it failed replies that say
  "P-02 | No | distance 20.00". Those are now pattern checks on the P-02 and P-03 lines.
- `needs-a-score-first` had `max: 0` without `min: 0`, which cannot pass.

## Bugs found and fixed (skill 0.5.0)

| Input | Before | Now | Why |
|---|---|---|---|
| Percentile NaN, infinite, 150 or -3 | Released | Refused | A percentile lies from 0 to 100 |
| `[]`, `{}` or `{"scores": []}` | Report written, exit 0 | Refused | Nothing was reviewed |
| `--min-weight-coverage nan` | Coverage check switched off | Refused | Every comparison with NaN is false |
| Results file saying 8 of 20 variants used | Released | Withheld | 40% is under the documented 90% floor |
| Missing variant with a negative weight | "biased downward" | "biased upward" | score = sum(dosage x weight) |
| Half call `A-`, AncestryDNA second allele column | Counted as measured | Not measured | Dosage is unknown |
| Endometriosis, polycystic ovary syndrome, prostatic hyperplasia, testis cancer for the other sex | Released | Withheld | Organ exists in one sex only |
| Prostate score labelled "Cancer" in the results file | Released to a woman | Withheld | The scoring file names the trait |
| Same raw score, different percentiles | Released | Withheld | A percentile is a cumulative distribution |
| GRCh37 and GRCh38 files for one score | The last one loaded was used | Refused | Which file was scored is unknown |
| `.txt.gz` from the PGS Catalog | Ignored | Read | Catalog download format |
| Person with 0 of 6 scores released | "Result released" | "Ancestry check passed" plus the counts | The report contradicted its own table |
| No genotype file given | "a genotype file was bound to one person" | "No genotype file was supplied" | Found by the evals |
| Blank marker count | "Too few ancestry markers" | "was not supplied" | Found by the evals |

Missing files and columns also gave a Python traceback and now give one line, and reports no longer show the
absolute paths of the inputs.
