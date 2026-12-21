import ClawBio.Equity.Score

/-!
# The rules equity-scorer keeps

Every rule here was written down before it was checked. Three more were
written down at the same time and do not hold; they are in `Findings.lean`
with their counterexamples, not weakened to fit.

AGENTS.md asks for these properties on scores and indices: "NaN, infinity and
empty input never produce a confident result", "more evidence in one direction
never moves the result the other way" and "output does not depend on input
order". The first splits in two here: the NaN half is rule 8 below, the
infinity half cannot be stated on `Int` at all and is a Hypothesis property on
the real Python instead (see `Score.lean`'s header and finding 4).

Everything is arithmetic on `Int` and `Nat`, so Lean's own kernel closes it.
No `native_decide`: the compiler stays out of the trusted base.
-/

namespace ClawBio.Equity

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

theorem inputCount : allInputs.length = 1440 := by decide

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
    allInputs.all (fun i => 0 ≤ heimScore i && heimScore i ≤ scoreUnit) = true := by
  decide

/-- **2. Every component stays inside the 0-1 it is documented as.** The four
components are each defined in SKILL.md as a fraction, and the report prints
them as such. -/
theorem componentsInRange :
    allInputs.all (fun i =>
      let c := components i
      (match c.representation with | none => true | some r => 0 ≤ r && r ≤ unit)
        && 0 ≤ c.heterozygosity && c.heterozygosity ≤ unit
        && 0 ≤ c.fst && c.fst ≤ unit
        && 0 ≤ c.geographic && c.geographic ≤ unit) = true := by
  decide

/-- **3. More heterozygosity never lowers the score.** The direction-of-
evidence property: heterozygosity balance is a diversity signal, so a cohort
measured as more heterozygous must not score as less equitable. -/
theorem moreHeterozygosityNeverLowers :
    allInputs.all (fun i =>
      hetValuesSpace.all fun h =>
        h < i.het || heimScore { i with het := h } ≥ heimScore i) = true := by
  decide

/-- **4. Computing more pairwise FST values never lowers the score.** FST
coverage is "the fraction of possible pairwise FST values actually computed",
so computing another one is more coverage, never less. -/
theorem moreFstPairsNeverLowers :
    allInputs.all (fun i =>
      fstCounts.all fun f =>
        f < i.fstComputed || heimScore { i with fstComputed := f } ≥ heimScore i) = true := by
  decide

/-- **5. The score does not depend on the order the populations arrive in.**
`pop_counts` is built from a `Counter` over a sample list, so its key order
follows the order samples appear in the VCF. Two runs over the same cohort
written in a different order must agree. The heterozygosity is laid over the
cohort in order too, so the reversal moves it with the cohort; only the
`firstNoCall` pattern then picks a different population, which is the point:
*which* population has no calls must not matter either. -/
theorem orderIndependent :
    allInputs.all (fun i =>
      heimScore { i with cohort := i.cohort.reverse } == heimScore i) = true := by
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
all of it on geographic spread the score is that spread. This is what makes
the weight normalisation worth stating: a user who zeroes a component expects
it gone, not scaled. -/
theorem weightZeroMeansIgnored :
    allInputs.all (fun i =>
      (i.weights != ⟨100, 0, 0, 0⟩
        || heimScore i == max 0 (min scoreUnit ((components i).representation.getD 0)))
      && (i.weights != ⟨0, 0, 0, 100⟩
        || heimScore i == max 0 (min scoreUnit (components i).geographic))) = true := by
  decide

/-- **8. A cohort in which no population has a single valid call is never
given a heterozygosity balance above zero.** This is the rule AGENTS.md
records as a past defect of this skill: `min(1.0, nan)` is `1.0`, so a
population with no calls scored as perfect heterozygosity balance. The
`np.isnan` filter in `compute_heterozygosity_balance` is the fix, and this
pins it. What the fix does *not* cover is a cohort where only *some*
populations have no calls, and a mean that is NaN for a reason other than a
NaN input; both are in `Findings.lean`. -/
theorem noCallsAnywhereScoresZeroBalance :
    allInputs.all (fun i =>
      i.pattern != HetPattern.allNoCall || (components i).heterozygosity == 0) = true := by
  decide

end ClawBio.Equity
