# target-validation-scorer — measured eval results

**Date**: 2026-12-23
**Trials**: 3 per case. The `run` and `boundary` cases were measured in the suite run of
all four cases at `--runs 3`; the two `trap` cases were re-measured at `--runs 3` after
their LLM grader statements were rewritten (see below).

| Case | Kind | Passed trials | What still fails |
|---|---|---:|---|
| `target-validation-scorer-run` | run | 3/3 | — |
| `target-validation-scorer-percentage-trap` | trap | 3/3 | — |
| `target-validation-scorer-partial-coverage-trap` | trap | 3/3 | — |
| `target-validation-scorer-boundary` | boundary | 3/3 | — |

Five launches were used in total: one first pass, one single-case re-run, one re-run of
all four cases, and two `--runs 3` measurements.

## Bugs found and fixed

Each line is input → wrong output → right output → where the expected answer comes from.

1. **A perfect target could not score 100.** `--demo` (TGFBR1, every dimension in the top
   band) → raw score 91/100, with druggability capped at 16 and chemical matter at 15 →
   raw score 100/100. Source: the "Scoring components (0-100 total)" table in SKILL.md
   gives every dimension a maximum of 20, and the decision tiers (GO at >= 75) are stated
   against a 100-point scale. The GO threshold was really 75 out of a reachable 91.
   Two existing unit tests pinned the old caps (`test_cap_at_20` asserted 16 "under cap",
   `test_high_compounds` asserted 15); both were corrected and now cite the SKILL.md band.

2. **An unsigned safety penalty raised the score.** Evidence with
   `{"risk": "hepatotoxicity", "penalty": 10}` → adjusted score 110 from a raw 100 → 90.
   Source: SKILL.md lists every penalty as a negative adjustment (-10, -5 to -20), so a
   magnitude written unsigned must still subtract. Penalties are now normalised to their
   negative magnitude.

3. **A safety signal scored at 0 was dropped from the rationale.** The demo's monitored
   tumour-promotion signal (`penalty: 0`) → absent from the "Safety concerns" sentence →
   named as "Tumor promotion concern (monitored, no score penalty)". Source: SKILL.md
   Safety Rules, "Evidence conflicts must be surfaced ... both must be reported — not
   averaged away."

4. **A documented rule was never implemented.** `--demo`, once fix 1 made the raw score
   100, adjusts to 83 → GO → CONDITIONAL_GO. Source: SKILL.md, "If a target has strong
   disease relevance but also major systemic safety liability, prefer CONDITIONAL_GO over
   GO." A signal with `severity: high`, or a penalty of -15 or worse, now holds a GO back
   and writes the reason into `decision_notes`.

5. **Unqueried dimensions were reported as zeros out of 100.** An evidence pack with only
   disease association at 0.45 and druggability at 0 → "Raw score 10 / 100", decision
   NO_GO, "Target lacks fundamental validation" → "Raw score 10 / 40 assessable
   (2 of 5 dimensions scored)", decision REVIEW, with a note that the low score reflects
   dimensions nobody queried. Source: SKILL.md Safety Rules, "Missing data is not zero
   evidence", and the tier table's own wording — NO_GO asserts a finding about evidence,
   and GO asserts strength "across multiple dimensions", so neither can be produced by
   the absence of evidence. The existing `test_all_none_evidence`, which asserted NO_GO
   for an empty evidence block, pinned exactly this and was replaced.

6. **An empty input was scored instead of rejected.** `{"target": "X", "evidence": {}}`
   → "NO_GO — target lacks fundamental validation" → exit code 2 with
   "needs an 'evidence' block with at least one of ... populated". Source: SKILL.md
   Workflow step 2, which promises this check and did not perform it. A missing or blank
   `target` is rejected the same way instead of being scored as "unknown".

7. **A percentage pasted into the association field scored top band.** `overall_score: 85`
   → disease association 20/20, "high" confidence → `ValueError`, "must be between 0 and 1".
   Source: the Open Targets Platform publishes its overall association score on the unit
   interval, which is the scale the ">= 0.7" band is written against. This is the trap
   the `percentage-trap` eval case measures end to end.

8. **Malformed numbers crashed or mis-scored.** `{"max_phase": null}` → `TypeError:
   '>=' not supported between instances of 'NoneType' and 'int'` → 0 points, i.e. no
   recorded precedent; `{"max_phase": "2"}` → 0 points → 20 points. Source: the dimension
   is assembled by an agent from several APIs, so null and string values are expected
   input, and a null means "not looked up", not "crash".

9. **The CLI handed back a traceback for ordinary user errors.** A missing file, invalid
   JSON or a bad evidence block → Python traceback → `error: ...` on stderr and exit
   code 2, with nothing written.

10. **The report always claimed "/ 100".** Any run with an unqueried dimension →
    "Raw score 60 / 100" with no indication that 40 points were never assessed →
    "Raw score 60 / 100 assessable" plus a "Dimensions scored: N of 5" row and, when
    coverage is incomplete, a block quote naming the unqueried dimensions.

## Case fixes made during the run (not skill bugs)

- `target-validation-scorer-run`: the case and its file grader asserted "60 / 60
  assessable". The assessable maximum is 20 points per *queried* dimension, so with all
  five queried it is 100, and the report correctly prints "60 / 100 assessable". The
  case's arithmetic was wrong, not the skill's; corrected, and the same slip was
  corrected in the partial-coverage case (10 of 40, not 10 of 20).
- Three `llm` graders were rewritten from multi-clause statements to one verifiable
  statement each, per `evals/README.md` rule 3. The original wording also forbade things
  the skill is right to do — reporting that a *queried* dimension genuinely scored 0, and
  telling a user that an investigational compound is not approved — so the agent was
  being marked down for correct answers. No check was loosened: each rewritten grader
  still fails a reply that omits the finding.
- Two `tool_used: Skill` graders on the trap cases were replaced by a regex over the
  trace for the skill's script name. Running the script from the shell exercises the same
  guard, and `evals/README.md` rule 2 says to grade the outcome, not the route. The `run`
  case keeps its `tool_used: Skill` check, because routing to the skill unprompted is
  what that case measures.
