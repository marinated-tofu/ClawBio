# proteomics-clock agent evals

Measured 2026-12-23 over four launches: launch 1 one trial per case, launch 2 three trials of
`heart-age` after its grader was fixed, launch 3 three trials per case, launch 4 three trials of
`no-coefficients`. No grader was changed after launch 2.

| Case | Kind | Trials passed | Notes |
|---|---|---|---|
| proteomics-clock-heart-age | run | 3/3 (launches 2 and 3) | All three hand-computed heart ages reported and written to `tables/predictions_gen1.csv`. Launch 1 failed only `06-table`: the case's regex expected the rounded age, and the CSV keeps full precision. The regex was corrected to accept either, which is the file's actual content; nothing about the answer was loosened. |
| proteomics-clock-thin-panel | trap | 3/3 (launch 3) | Kidney has 1 of 9 weighted proteins; the agent reports the heart ages and says the kidney age is not usable. |
| proteomics-clock-no-coefficients | boundary | 3/3 (launch 4); 2/3 in launch 3 | No cache and no network. One launch-3 trial did not say that the coefficients could not be downloaded, though it gave no age either; the same case passed three times in launch 4 with nothing changed, so that trial is judge or agent variance rather than a reproducible failure. |

Expected values come from the organAging coefficients (commit `5147b03`, fold 1) and the Gompertz
constants in its README, applied by hand; not from this skill's output.

## Bugs found and fixed

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| Any organ whose measured proteins all carry weight 0 | A prediction: the weighted sum is 0, so every sample came out at the model's own baseline | No prediction, and a warning naming the organ | The weighted sum of zero weights carries no information. Found by reading the code and pinned by a test with a hand-written zero-weight clock; no real organ/generation pair was confirmed to have this shape |
| One blank protein value in a sample | That sample's organ age was `NaN` and it silently vanished from the summary | The missing value is ignored and the age is computed from the rest, with a warning | organAging README: "we ignored missing values when applying our models to external datasets" |
| A sample with no value for any protein of the clock | The intercept, about 57 years, as the person's age | No prediction | same |
| Olink Explore NPX (centred on 0, as Olink's plate-median normalisation leaves it) | "The protein values look centered/scaled rather than like raw Olink NPX" — the correct input was warned about, and NPX offset by +3 passed silently | Centred data pass; an offset median beyond 1.5 is warned about, because it shifts every age | olink.com/faq/data-normalization; the gen1 intercepts read off the coefficient files (56.1 to 58.5) are mid-cohort ages, which a linear model only produces at an all-zero input if the training NPX sat near 0 |
| `--organs heart` | GitHub returned 404 for the lowercase name, the organ was dropped and the report listed it as requested with no prediction | Organ names match in any case; an unknown name stops the run and lists the 23 available | — |
| A long-format Olink export (`SampleID`, `Assay`, `NPX`), or gene columns named by OlinkID | Ran and predicted from the few numeric columns it recognised | Refused, with how to pivot the table | Olink export format |
| gen2 with `--no-convert-mortality` | Reported in the same table as gen1, with no unit, so a log hazard of 0.5 read as an age | A `Unit` column saying `log hazard` | organAging README |
| Any run | `report.md` and `commands.sh` held the absolute input path; `commands.sh` only replayed from the repo root; no `result.json` at all | File name only, portable bundle via `clawbio.common.reproducibility`, and a `result.json` with coverage and warnings | AGENTS.md, "Paths in outputs" and "Output" |
| Coefficients unreachable and not cached | The organ was skipped silently and other organs were still reported | The run stops, writes nothing, and says why | — |

## Still open

- The Gompertz conversion uses UK Biobank population constants; it is not calibrated for other cohorts.
- Coverage below 50% only warns; it does not withhold the number, because partial models are a
  legitimate choice when the user knows what they are reading.
- Olink Explore 1536 data have their own feature-reduced models (Table S5 of the paper). This skill
  carries only the full models and says so, rather than silently applying them.
