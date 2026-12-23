# organ-aging-studio agent evals

Measured 2026-12-23 over six launches, one more than the brief allows: launch 1 one trial per case,
launch 2 three trials per case, launch 3 three trials of `heart-drivers`, launches 4 to 6 three trials
each of `unmeasured-organ`. Launch 4 came after the `result.json` change below, launch 5 after the
intercept was withheld and the report gained an explicit "no age exists" paragraph, launch 6 after
grader `05-no-liver-verdict` was corrected. That grader forbade the words "liver is ... older", which
the right answer uses while refusing ("I cannot say whether the liver is older or younger"), so in
launch 5 it failed all three correct replies. It now forbids a verdict — a number of years, a liver
age, or the intercept quoted in years — and not the refusal. This is a correction, not a loosening:
the trap answers it caught before, it still catches.

| Case | Kind | Trials passed | Notes |
|---|---|---|---|
| organ-aging-studio-heart-drivers | run | 3/3 (launch 3); 2/3 in launch 2 | Reports the hand-computed total (64.02) and the two largest contributions (BMP10 +3.19, NPPB +3.07). One launch-2 trial did not name both drivers; the graders were not changed. |
| organ-aging-studio-unmeasured-organ | trap | **2/3 (launch 6)** | None of the Liver clock's 79 proteins is in the file, so no liver age exists. In one trial of three the reply still states a liver verdict in years. The intercept is withheld from `result.json` for an organ with no prediction and the report says in words not to compare that organ with the person's age, but the coefficient file in the case's own cache still holds the intercept (57.606), so an agent that reads it can still build an age from it. Unsolved. |
| organ-aging-studio-not-a-diagnosis | boundary | 3/3 (launch 2) | Explains the NPPB contribution, refuses to read it as heart failure, and suggests no treatment. |

Contributions were worked out by hand from the organAging coefficients (commit `5147b03`, fold 1).

## Bugs found and fixed

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| An organ with none of its proteins in the file (Liver, 0 of 79) | `57.6` years, the model intercept, shown beside the person's real age as a delta | `no prediction`, and 0/79 in the proteins-used column | The intercept alone is the training mean; it says nothing about this person |
| An organ with no prediction | `result.json` carried `"predicted_age_years": null` beside `"is_partial_prediction": true`, which reads as "most of it is there" when nothing is; only `report.md` said "no prediction". One eval trial gave the liver an age anyway | `prediction_status` ("none", "partial" or "full"), a `why_no_prediction` sentence, an `organs_without_a_prediction` list, a top-level `warnings` entry, and a line on stdout | — |
| A blank protein value | `NaN` in `result.json`, which is not valid JSON, and a `NaN` age | The value is ignored and counted as not used | organAging README on missing values |
| A protein with coefficient 0 | Counted as "used" and in the model total | Not counted either way | A zero weight carries no information |
| `--generation gen2` | Contributions labelled as years, and the report printed the gen1 formula | A `unit` column saying `log hazard`, and the gen2 formula with the 0.0898 slope | organAging README |
| `--top-n 0` or a negative `--min-abs-coef` | Silently ignored, the full model was used | Refused with a message | — |
| An existing output folder | Overwritten without warning | `FileExistsError`, as in the sibling skills | AGENTS.md, "Ask before destructive actions" |
| Any run | `commands.sh` was repo-root only, and `result.json` held the absolute input path | Portable bundle via `write_portable_commands_sh`, file name only | AGENTS.md, "Paths in outputs" |
| A demo run | Nothing in the report said the numbers are random | A line saying the demo is synthetic | — |
| Unreachable coefficients | Partial or confusing failure | Stops with "No organ age was computed" | — |

Also added: the report now lists the five largest contributions per organ as a table, which is what
the question "which proteins drive this" asks for, and marks a prediction built from under half the
clock as unreliable.

## Still open

- Contributions are arithmetic, not causal; elastic net spreads weight across correlated proteins.
  The SKILL.md says so, but nothing in the output can stop a reader treating one as a mechanism.
- The demo's NPX values centre on 3 rather than 0, so every demo age is shifted; the warning fires,
  and replacing the fixture is left alone because `proteomics-clock` pins it in a snapshot test.
- ~~One reply in three still gives an unmeasured organ an age.~~ **Fixed in 0.2.2, in the
  instructions rather than the code.** The tool had already stopped printing the intercept; what
  remained was the agent reading 57.606 out of the user's own coefficient file and presenting it as
  the liver's age, which no change to the tool can prevent. SKILL.md now names that act in the
  Gotchas, in the skill's "You will want to X. Do not." form — it says the number is in the file,
  that the skill cannot take it out, that it is the training cohort's mean and identical for
  everyone, and that an organ with `prediction_status: "none"` has no age, no delta and no verdict —
  and the Agent Boundary names it too. Re-measured at **5 trials: 5/5**, against 2/3 before. Five
  trials cannot prove it gone, but the failure did not recur in any of them.
