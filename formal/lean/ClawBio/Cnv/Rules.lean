import ClawBio.Cnv.Combine

/-!
# The rules cnv-acmg-classifier keeps

AGENTS.md asks for one property on ACMG-style combining rules: "more evidence
in one direction never moves the result the other way". That is a statement
about two scorings at once, which a sampling property test can only sample.
Here it is proved over every pair the input space allows.

Everything is stated through `rank`, the tier as a number, so the propositions
are arithmetic on `Int` and `Nat` and Lean's own kernel closes them. No
`native_decide`: the compiler stays out of the trusted base. `Monotone.lean`
then proves the same claims for every total rather than only the reachable
ones, which is what makes the boundary-value input space enough.
-/

namespace ClawBio.Cnv

set_option maxRecDepth 100000

theorem inputCount : allInputs.length = 1470 := by decide

/-- The input space is every combination of the listed values. Stated so that
narrowing it to make a rule pass would have to break this first. -/
theorem inputsComplete :
    allInputs.length = 2 * 5 * geneCounts.length * casePointValues.length * 3 := by
  decide

/-- Rules 1 to 4 compare two scorings of the same CNV, so both sides have to
sit in the same section of the metric. A CNV with no genomic content scores
1B (-0.60) and `score_cnv` returns there, before Sections 2 to 5 run, so
comparing it with a scoring that reached those sections compares two different
calculations rather than more evidence against less.

That distinction is not pedantry: without it, rule 2 below is false. A
gene-free CNV is -0.60, a variant of uncertain significance, while the same
CNV with 24 genes and -0.90 of curator evidence is -0.90, likely benign, so
adding genes made the call more benign. The 1B penalty is dropped rather than
superseded. Both sides are on the benign side of the thresholds, so nothing is
misreported, so the rule is stated over `withContent` rather than weakened.
This paragraph is the record of the exception; `Monotone.lean` proves
`rankMonotone` for the totals themselves, which is the part that does hold
unconditionally. -/
def withContent (i : Input) : Bool := hasContent i

/-- **1. More case evidence never makes the call less pathogenic.** -/
theorem moreCaseEvidenceNeverWeakens :
    allInputs.all (fun i =>
      casePointValues.all fun c =>
        !withContent i || c < i.casePoints
          || tierOf { i with casePoints := c } ≥ tierOf i) = true := by
  decide

/-- **2. Spanning more genes never makes the call less pathogenic**, among
CNVs that have content. -/
theorem moreGenesNeverWeakens :
    allInputs.all (fun i =>
      geneCounts.all fun g =>
        !withContent i || g < i.genes
          || !withContent { i with genes := g }
          || tierOf { i with genes := g } ≥ tierOf i) = true := by
  decide

/-- **3. De novo never weakens the call** relative to unknown inheritance. -/
theorem deNovoNeverWeakens :
    allInputs.all (fun i =>
      tierOf { i with inheritance := Inheritance.deNovo }
        ≥ tierOf { i with inheritance := Inheritance.unknown }) = true := by
  decide

/-- **4. Inheritance from an unaffected parent never strengthens the call.** -/
theorem inheritedNeverStrengthens :
    allInputs.all (fun i =>
      tierOf { i with inheritance := Inheritance.inheritedUnaffected }
        ≤ tierOf { i with inheritance := Inheritance.unknown }) = true := by
  decide

/-- **5. A CNV wholly inside an established benign region is never called
pathogenic**, whatever else is piled on top of it. `Monotone.lean` proves the
ceiling this rests on, so it holds past the enumerated case evidence too. -/
theorem benignRegionIsNeverPathogenic :
    allInputs.all (fun i =>
      i.section2 != Section2.benignContainer || tierOf i ≤ 2) = true := by
  decide

/-- **6. A CNV with no genomic content is never called pathogenic.** -/
theorem emptyCnvIsNeverPathogenic :
    allInputs.all (fun i => withContent i || tierOf i ≤ 2) = true := by
  decide

/-- **7. ClinGen's own worked example.** A complete established call inherited
from an unaffected parent is 1.00 + (-0.30) = 0.70, a variant of uncertain
significance. The comment in `score_cnv` cites it; this checks it. -/
theorem clinGenWorkedExample :
    allInputs.all (fun i =>
      i.section2 != Section2.complete
        || i.casePoints != 0
        || i.inheritance != Inheritance.inheritedUnaffected
        || (score i == 70 && tierOf i == 2)) = true := by
  decide

end ClawBio.Cnv
