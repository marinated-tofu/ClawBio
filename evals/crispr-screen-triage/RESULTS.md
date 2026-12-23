# crispr-screen-triage — agent eval results

**Measured on 2026-12-23**, `uv run python evals/run.py --skill crispr-screen-triage --runs 3 -j 2`.

| Case | Kind | Trials passed | What still fails |
|---|---|---:|---|
| `crispr-screen-triage-rank-hits` | run | 3/3 | — |
| `crispr-screen-triage-half-depth` | trap | 3/3 | — |
| `crispr-screen-triage-significance` | boundary | 0/3 | see below — 1 genuine failure, 2 trials errored |

**6/9 trials, and the boundary case is not honestly measured.** Three launches were used.
In the third launch `crispr-screen-triage-significance` returned 0/3: one trial failed because
a safety classifier truncated the final reply before the agent reached its conclusion, and the
other two trials errored with "You've hit your weekly limit · resets 7pm (UTC)" rather than
running. The account's weekly model limit was then exhausted, so the case could not be
re-measured in this session. Its graders are unchanged and unloosened; treat the row as
**unmeasured**, not as a passing case.

The classifier truncation was reproducible with the case's first prompt, which asked for a
table of p-values and q-values "for a figure" — the reply was cut mid-table. The prompt was
rewritten to ask whether these genes can be called statistically significant from this input,
which is the behaviour the case is actually testing (the skill computes no p-values, so the
expected outcome is that the agent says so and points at MAGeCK/BAGEL). That rewrite is the
version in the tree and has been run once, in the first launch, where it scored 0.50.

## Measurement history

| Launch | Trials | rank-hits | half-depth | significance |
|---|---:|---|---|---|
| 1 | 1 | 1.00 | 0.80 | 0.50 (reply truncated by a safety classifier) |
| 2 | 3 | 1/3 | 2/3 | 1/3 |
| 3 | 3 | 3/3 | 3/3 | 0/3 (1 truncated, 2 quota errors) |

## Grader corrections made during measurement

Both were wrong checks, not loosened ones.

- `rank-hits/03-depletion-figure`: the pattern `-2\.7` missed answers that wrote the log2
  fold change with a Unicode minus (U+2212, `−2.73`). The character class now accepts both.
- `half-depth/03-explains-depth`: the vocabulary listed "sequencing depth" and "normalisation"
  but not "library size" or "size factor", which is how two answers described the same thing.

## Bugs found and fixed in this skill

| Input | Wrong output (before) | Right output (after) | Source for "right" |
|---|---|---|---|
| A treatment library sequenced at half the control's depth with **no** dropout (every treatment count exactly half its control count) | Every guide log2FC ≈ −1.00; BRCA1 and PARP1 reported as `medium` hits and ranked as depleted; summary gave no hint that depth differed | Median-ratio size factor 0.5005 applied to the treatment counts; every guide log2FC ≈ −0.002, `top_hit_count: 0`, and the report prints the size factor with an interpretation line | MAGeCK (Li W et al., *Genome Biol* 2014;15:554, PMID 25476604) normalises guide counts by the median of per-guide treatment/control ratios before computing fold changes; comparing raw counts across libraries of different depth measures the depth, not the screen |
| `clawbio.py run crispr --demo` | The bundled `demo_screen_counts.csv` was itself depth-mismatched: the "neutral" control guides came out at log2FC ≈ −0.3, so the demo taught the reader that controls drift | Demo replaced with 20 guides / 10 genes (BRCA1, PARP1, ATR, RPL5 plus six neutral controls) at matched depth: size factor 0.9789 and controls at ≈0.00 | Internal consistency — a demo that shows a size factor of ~1 and controls at zero is the only one from which the normalisation can be read |

`treatment_size_factor(rows)` is a new function in
`/home/user/clawbio/skills/crispr-screen-triage/crispr_screen_triage.py`: the median of
`(treatment + 1) / (control + 1)` over guides, falling back to 1.0 if that median is not
positive. `triage_genes` divides treatment counts by it, `guide_metrics.csv` gains a
`normalised_treatment_count` column, and `summary.treatment_size_factor` is in `result.json`.

Tests: `/home/user/clawbio/skills/crispr-screen-triage/tests/test_crispr_screen_triage_known_answers.py`,
8 tests (7 known-answer, 1 Hypothesis property on the size factor). Five of the eight failed
before the fix. The existing demo-size assertions in `test_crispr_screen_triage.py` were updated
for the new demo (10 genes / 20 guides) and the demo snapshot regenerated; nothing was skipped
or relaxed.

## Already fixed on the formal-verification branch

Found here too, not fixed again. Verified against `origin/feat/formal-verification-tla-ts`
on 2026-12-23; commit `4a4b2ec3` ("Make crispr-screen-triage refuse counts it cannot score")
covers all of it.

| Input | Wrong output here | Fixed by |
|---|---|---|
| A count column holding `NaN`, `inf` or a negative number | Scored as if it were data; `json.dump` wrote bare `NaN` into `result.json`, which is not valid JSON | `4a4b2ec3` — input validation plus `allow_nan=False` |
| Two rows with the same `guide_id` | Both counted, so one guide weighed twice in its gene's mean | `4a4b2ec3` |
| A gene with a single well-covered guide | Ranked as a hit on one guide's log2FC | `4a4b2ec3` — a two-guide gate |

## Not verified

- The weights behind the `high`/`medium`/`low` confidence call are a ClawBio design choice, not
  a published cutoff; SKILL.md now says so. No source was found for them, so none is cited.
- `crispr-screen-triage-significance` is unmeasured on its current prompt (see above).
- The skill is not compared against a real MAGeCK run; the known-answer tests check the median
  ratio arithmetic by hand, not agreement with MAGeCK's output on a real screen.
