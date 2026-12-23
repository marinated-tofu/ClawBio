import ClawBio.Cnv.Rules

/-!
# Monotonicity for every total, not only the reachable ones

`Rules.lean` proves the ClinGen combining rules over the boundary values of
each input, which is every value that can change an outcome today. This file
proves the arithmetic underneath for every total an `Int` can take, so the
claims still hold if a future section, point value or threshold makes totals
reachable that the enumeration never saw.

Everything here is by `omega` or by case analysis, with no enumeration and no
bound.
-/

namespace ClawBio.Cnv

/-- **A higher total is never a weaker classification.** This is what makes
"more evidence never weakens the call" follow from "this evidence adds
points", for any point value rather than only the ones in the table today. -/
theorem rankMonotone {x y : Int} (h : x ≤ y) : rank x ≤ rank y := by
  unfold rank pathogenic likelyPathogenic likelyBenign benign
  by_cases hx1 : x ≥ 99 <;> by_cases hx2 : x ≥ 90 <;> by_cases hx3 : x > -90 <;>
    by_cases hx4 : x > -99 <;> by_cases hy1 : y ≥ 99 <;> by_cases hy2 : y ≥ 90 <;>
    by_cases hy3 : y > -90 <;> by_cases hy4 : y > -99 <;>
    simp [hx1, hx2, hx3, hx4, hy1, hy2, hy3, hy4] <;> omega

/-- **Every total lands in one of the five tiers.** Nothing falls through the
thresholds into something that is not a tier. -/
theorem rankIsATier (x : Int) : rank x ≤ 4 := by
  unfold rank
  by_cases h1 : x ≥ pathogenic <;> by_cases h2 : x ≥ likelyPathogenic <;>
    by_cases h3 : x > likelyBenign <;> by_cases h4 : x > benign <;>
    simp [h1, h2, h3, h4]

/-- **The classification and the tier always agree.** `classify` and `rank`
read the same thresholds, so a change to one that is not made to the other
breaks this. -/
theorem classifyMatchesRank (x : Int) :
    classify x = ["Benign", "Likely benign", "Variant of uncertain significance",
                  "Likely pathogenic", "Pathogenic"][rank x]! := by
  unfold classify rank
  by_cases h1 : x ≥ pathogenic <;> by_cases h2 : x ≥ likelyPathogenic <;>
    by_cases h3 : x > likelyBenign <;> by_cases h4 : x > benign <;>
    simp [h1, h2, h3, h4]

/-- The Section 4 clamp really does bound the case evidence, whatever the
analyst enters. -/
theorem clampBounded (x : Int) : -caseEvidenceCap ≤ clamp x ∧ clamp x ≤ caseEvidenceCap := by
  unfold clamp caseEvidenceCap
  omega

/-- **A CNV wholly inside an established benign region can never be called
pathogenic**, for any case evidence at all, not just the enumerated values.
Section 2F is -100 and suppresses Section 3, so the most that can follow is
the Section 4 clamp (at most 90) and de novo (45), which reaches 35: short of
the 90 that "Likely pathogenic" needs. -/
theorem benignRegionCeiling (case : Int) (inh : Int) (hinh : inh = 0 ∨ inh = deNovoPoints) :
    rank (-100 + clamp case + inh) ≤ 2 := by
  have hc := clampBounded case
  have hcap : caseEvidenceCap = 90 := rfl
  rw [hcap] at hc
  have hdn : deNovoPoints = 45 := rfl
  have hbound : -100 + clamp case + inh ≤ 35 := by
    rcases hinh with h | h <;> subst h <;> rw [hdn] at * <;> omega
  -- Below "Likely pathogenic", `rank` is 2, 1 or 0, all of which satisfy the goal.
  unfold rank pathogenic likelyPathogenic likelyBenign benign
  have h1 : ¬ ((-100 + clamp case + inh : Int) ≥ 99) := by omega
  have h2 : ¬ ((-100 + clamp case + inh : Int) ≥ 90) := by omega
  simp only [h1, h2, if_false]
  by_cases h3 : ((-100 + clamp case + inh : Int) > -90) <;>
    by_cases h4 : ((-100 + clamp case + inh : Int) > -99) <;>
    simp [h3, h4]

end ClawBio.Cnv
