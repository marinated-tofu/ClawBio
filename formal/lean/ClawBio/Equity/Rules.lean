import ClawBio.Equity.Score

/-!
# The rules equity-scorer keeps

Every rule here was written down before it was checked. Rules 9 to 14 were
written as rules the code did *not* keep: each was a finding, recorded with
its counterexample, and each is now a theorem because the code was fixed. The
`Findings.lean` that held them is gone; nothing in it is still false. Each one
also has a test against the real Python in
`skills/equity-scorer/tests/test_equity_properties.py`, so the fix is pinned
on both sides.

AGENTS.md asks for these properties on scores and indices: "NaN, infinity and
empty input never produce a confident result", "more evidence in one direction
never moves the result the other way" and "output does not depend on input
order". The infinity half of the first cannot be stated on `Int` at all and is
a Hypothesis property on the real Python instead; see `Score.lean`'s header.

Everything is arithmetic on `Int` and `Nat`, so Lean's own kernel closes it.
No `native_decide`: the compiler stays out of the trusted base.
-/

namespace ClawBio.Equity

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

theorem inputCount : allInputs.length = 1584 := by decide

/-- The input space is every combination of the listed values. Stated so that
narrowing it to make a rule pass would have to break this first. -/
theorem inputsComplete :
    allInputs.length =
      cohorts.length * patterns.length * hetValuesSpace.length
        * fstCounts.length * weightSets.length := by
  decide

/-- **1. The score never leaves the 0-100 it is documented as.** SKILL.md
calls the HEIM Equity Score "a composite 0-100 score"; a report that printed
101/100 or -3/100 would be read as a number on that scale. -/
theorem scoreInRange :
    allInputs.all (fun i =>
      match heimScore i with
      | none => true
      | some s => 0 ≤ s && s ≤ scoreUnit) = true := by
  decide

/-- **2. Every component stays inside the 0-1 it is documented as.** -/
theorem componentsInRange :
    allInputs.all (fun i =>
      let c := components i
      (match c.representation with | none => true | some r => 0 ≤ r && r ≤ unit)
        && (match c.heterozygosity with | none => true | some h => 0 ≤ h && h ≤ unit)
        && (match c.fst with | none => true | some f => 0 ≤ f && f ≤ unit)
        && 0 ≤ c.geographic && c.geographic ≤ unit) = true := by
  decide

/-- **6. A higher score never gets a worse rating.** The bands in SKILL.md's
interpretation table are an order, and the chain of conditionals in
`compute_heim_score` has to respect it. -/
def ratingRank : Rating → Nat
  | Rating.critical => 0
  | Rating.poor => 1
  | Rating.fair => 2
  | Rating.good => 3
  | Rating.excellent => 4

theorem ratingFollowsScore :
    (List.range 10001).all (fun n =>
      ratingRank (ratingOf (n : Int)) ≥ ratingRank (ratingOf ((n : Int) - 1))) = true := by
  decide

/-- **7. A component with no weight cannot move the score.** With all the
weight on the representation index the score is that index, to the unit; with
all of it on geographic spread the score is that spread. A user who zeroes a
component expects it gone, not scaled. -/
theorem weightZeroMeansIgnored :
    allInputs.all (fun i =>
      cohortTotal i.cohort == 0
      || ((i.weights != ⟨100, 0, 0, 0⟩
            || heimScore i == some (max 0 (min scoreUnit ((components i).representation.getD 0))))
          && (i.weights != ⟨0, 0, 0, 100⟩
            || heimScore i == some (max 0 (min scoreUnit (components i).geographic)))))
      = true := by
  decide

/-- **8. A cohort in which no population has a single valid call is never
given a heterozygosity balance.** This is the rule AGENTS.md records as a past
defect of this skill: `min(1.0, nan)` is `1.0`, so a population with no calls
scored as perfect heterozygosity balance. The answer is not zero either, which
would be the worst possible diversity: it is `none`, with a reason beside it.
Rule 12 covers the case the original fix missed, where only some populations
have no calls. -/
theorem noCallsAnywhereHasNoBalance :
    allInputs.all (fun i =>
      i.pattern != HetPattern.allNoCall
        || cohortTotal i.cohort == 0
        || (components i).heterozygosity == none) = true := by
  decide

end ClawBio.Equity
