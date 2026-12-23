import ClawBio.Equity.Rules

/-!
# equity-scorer: the rules that were findings

Each rule here was written down as a rule the code did **not** keep: it was a
finding, recorded with its counterexample in a `Findings.lean` that is now
gone, because the Python was fixed. Each also has a test against the real code
in `skills/equity-scorer/tests/test_equity_properties.py`, so the fix is
pinned on both sides.

Separate module for the same reason as `Monotone.lean`: `decide` keeps every
proof term it builds, and all of equity-scorer's rules in one module runs the
kernel out of memory.
-/

namespace ClawBio.Equity

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-! ## The rules that were findings

Each of these was false before the fix; the counterexample is in the test of
the same name in `test_equity_properties.py`. -/

/-- **9. A cohort whose ancestry is not in the reference is never given a
representation index** (findings 1 and 3). The guard used to read
`pop_counts.get("UNKNOWN", 0)`, so it fired for one spelling of one label; a
cohort written `"unknown"`, or labelled with a population the reference does
not know, was handed an index of 0.74 and no warning. A deviation from a
global proportion can only be measured against a population the reference
knows, so every such label now counts as unknown. -/
theorem unknownAncestryIsAlwaysFlagged :
    cohorts.all (fun c =>
      !((normalised c).all fun x => !isReference x.1)
        || cohortTotal c == 0
        || representationIndex c == none) = true := by
  decide

/-- **10. The letter case of a label never changes the score** (finding 2).
`compute_geographic_spread` upper-cased a label and
`compute_representation_index` did not, so the two components of one score
disagreed about whether `"afr"` was African, and a cohort written in lower
case scored 41.25/100 where the same cohort in upper case scored 21.30/100.
Stated over the whole space: normalising every label leaves the score
alone. -/
theorem labelCaseNeverChangesTheScore :
    allInputs.all (fun i =>
      heimScore { i with cohort := i.cohort.map fun x => (normalisePop x.1, x.2) }
        == heimScore i) = true := by
  decide

/-- **11. Ancestry the reference does not know never outscores ancestry it
does** (finding 3). The index used to floor at `1 - 0.26 = 0.74` for a cohort
with no reference ancestry at all, four times the 0.17 a genuine all-African
cohort earns. -/
theorem unrecognisedNeverOutscoresReference :
    cohorts.all (fun c =>
      !((normalised c).all fun x => !isReference x.1)
        || (representationIndex c).getD 0
             ≤ (representationIndex [(Pop.afr, 10)]).getD 0) = true := by
  decide

/-- **12. A population with no valid calls is never hidden** (finding 5). The
`np.isnan` filter dropped it and nothing in the result said so. It is now
counted out of `n_populations_measured`, which is what the FST coverage
denominator uses, so a pair that could never be computed is not counted
against the run either. -/
theorem noCallPopulationIsNotHidden :
    allInputs.all (fun i =>
      unmeasured (hetValues i) == 0
        || (measuredPops i + unmeasured (hetValues i) == (normalised i.cohort).length
            && measuredPops i < (normalised i.cohort).length)) = true := by
  decide

/-- **13. A cohort with no samples is never scored** (finding 6). A label with
a count of zero used to be counted as a population and as a continent, so a
cohort of nothing but those scored 27.85/100, "Poor". -/
theorem cohortWithNoSamplesIsNotScored :
    allInputs.all (fun i =>
      (cohortTotal i.cohort == 0) == (heimScore i == none)) = true := by
  decide

end ClawBio.Equity
