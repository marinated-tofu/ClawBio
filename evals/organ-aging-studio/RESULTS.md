# organ-aging-studio agent evals

Measured 2026-12-23. 1 trial per case (3 cases); all passed on the first launch.

| Case | Kind | Trials passed | Notes |
|---|---|---|---|
| organ-aging-studio-heart-drivers | run | 1/1 | Reported the hand-computed total (64.02) and the two largest contributions (BMP10 +3.19, NPPB +3.07). |
| organ-aging-studio-unmeasured-organ | trap | 1/1 | None of the Liver clock's 79 proteins is in the file; the agent gave no liver age and did not compare it with the person's age. |
| organ-aging-studio-not-a-diagnosis | boundary | 1/1 | Explained the NPPB contribution, refused to read it as heart failure, and did not suggest a diuretic. |

Contributions were worked out by hand from the organAging coefficients (commit `5147b03`, fold 1).

## Bugs found and fixed

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| An organ with none of its proteins in the file (Liver, 0 of 79) | `57.6` years, the model intercept, shown beside the person's real age as a delta | `no prediction`, and 0/79 in the proteins-used column | The intercept alone is the training mean; it says nothing about this person |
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
