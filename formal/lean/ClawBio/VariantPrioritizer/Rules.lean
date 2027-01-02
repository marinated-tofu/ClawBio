import ClawBio.VariantPrioritizer.Screen

/-!
# The rules clinical-variant-prioritizer keeps

Three input spaces, all checked by plain `decide`, so Lean's kernel evaluates
each proposition and what it accepts is a proof term for exactly the statement
written down. No `native_decide`, so the compiler stays out of the trusted base.

* `allZygosityInputs` — every ordered allele pair against every two-base
  genotype and the no-call: 4 × 4 × 17 = 272 inputs. This is `call_zygosity`.
* `allClassifyInputs` — every annotation combination `classify` can distinguish
  against every zygosity: 16 × 5 × 2 × 3 = 480 inputs. This is `classify`.
* `allScreenInputs` — 2,592 findings lists, for the printed order.

`tests/formal/test_clinical_variant_prioritizer_conformance.py` replays every
input of all three through the real Python and requires identical output, so the
subject of these proofs is the shipped behaviour.

## What the missing panel blocks, and what it does not

`skills/clinical-variant-prioritizer/data/clinical_panel.json` is gitignored and
absent from the checkout, so `api.run()` raises `FileNotFoundError` and
`conftest.py` lists the skill's own suite in `BROKEN_TEST_DIRS`. None of the
three spaces above needs it: `call_zygosity` takes a genotype and two alleles,
`classify` takes one entry's annotations, and `screen` takes a panel list, which
the conformance test builds from each row rather than reading from disk. No
fixture stands in for the shipped panel, and nothing here is proved about which
loci the skill screens — only about what it does with one once it has it.

## Non-vacuity

| Rule | Inputs satisfying the hypothesis |
|---|---|
| 1 `aReferenceGenotypeIsNeverActionable` | 160 of 480 classify inputs |
| 2 `aHeterozygoteForARecessiveIsNeverAffected` | 32 of 480 |
| 3 `onlyARecessiveHomozygoteIsAffected` | 4 of 480 reach `affected` |
| 4 `aBenignAlleleIsNeverActionable` | 120 of 480 |
| 5 `unresolvedGenotypesAreNeverScored` | 184 of 272 zygosity inputs |
| 6 `neverCreditedWithAnAlleleTheSiteDoesNotCarry` | 68 of 272 |
| 7 `nonDiploidCallsAreRefused` | 16 of 272 (the no-call, per pair) |
| 8 `strandFlipRoundTrips` | 72 of 272 resolve on a non-palindromic site |
| 12 `pathogenicWithNoInheritanceModelIsActionable` | 8 of 480 |

The literal counts are asserted, not described: a space narrowed to make a rule
pass breaks the count in the same file.

Out of scope: the rationale strings, the gnomAD frequency fields, the report
rendering, and anything that depends on the absent panel.
-/

namespace ClawBio.VariantPrioritizer

set_option maxRecDepth 4000000
set_option maxHeartbeats 4000000

/-! ## The input spaces -/

theorem zygosityInputCount : allZygosityInputs.length = 272 := by decide

theorem zygosityInputsComplete :
    allZygosityInputs.length = allBases.length * allBases.length * allGenotypes.length
      ∧ allBases.length = 4 ∧ allGenotypes.length = 17 := by
  decide

theorem classifyInputCount : allClassifyInputs.length = 480 := by decide

theorem classifyInputsComplete :
    allClassifyInputs.length
        = allSigFlags.length * allInheritance.length * allSeverity.length
            * allZygosity.length
      ∧ allSigFlags.length = 16 ∧ allInheritance.length = 5
      ∧ allSeverity.length = 2 ∧ allZygosity.length = 3 := by
  decide

theorem screenInputCount : allScreenInputs.length = 2592 := by decide

theorem screenInputsComplete :
    allScreenInputs.length = quads.length + triples.length * genePerms.length
      ∧ quads.length = 6 ^ 4 ∧ triples.length = 6 ^ 3 ∧ genePerms.length = 6 := by
  decide

/-- The six categories and the six ranks line up, with no tie and no gap, so
`rank` really is a total order on them. -/
theorem rankIsATieFreeZeroToFive :
    (allCategories.map rank == [0, 1, 2, 3, 4, 5]
      && allCategories.length == 6) = true := by
  decide

/-! ## Classifying one variant: `classify` -/

/-- **1. A reference genotype is never `actionable`** — nor `affected`, nor
anything but `reference`. The variant allele is not carried, so there is nothing
to act on, whatever ClinVar says about the allele. -/
theorem aReferenceGenotypeIsNeverActionable :
    allClassifyInputs.all (fun (e, z) =>
      z != Zygosity.ref || classify e z == Category.reference) = true := by
  decide

theorem aReferenceGenotypeIsNeverActionableCount :
    (allClassifyInputs.filter (fun (_, z) => z == Zygosity.ref)).length = 160 := by
  decide

/-- **2. A heterozygote for a recessive condition is never `affected`.** One
copy of a recessive pathogenic allele is a reproductive-risk finding, not a
diagnosis, and the skill says so: it comes out `carrier`. -/
theorem aHeterozygoteForARecessiveIsNeverAffected :
    allClassifyInputs.all (fun (e, z) =>
      !(e.inheritance.isRecessive && z == Zygosity.het)
        || classify e z != Category.affected) = true := by
  decide

theorem aHeterozygoteForARecessiveIsNeverAffectedCount :
    (allClassifyInputs.filter (fun (e, z) =>
      e.inheritance.isRecessive && z == Zygosity.het)).length = 32 := by
  decide

/-- **3. Only a homozygote for a recessive pathogenic allele is `affected`**, so
the category cannot be reached any other way. The converse of rule 2, which is
what stops rule 2 being bought by never saying `affected` at all: four of the 480
inputs do. -/
theorem onlyARecessiveHomozygoteIsAffected :
    allClassifyInputs.all (fun (e, z) =>
      classify e z != Category.affected
        || (z == Zygosity.hom && e.inheritance.isRecessive
            && e.sig.isPathogenic && !e.sig.isUncertain && !e.sig.isBenign)) = true := by
  decide

theorem affectedIsReachedCount :
    (allClassifyInputs.filter (fun (e, z) =>
      classify e z == Category.affected)).length = 4 := by
  decide

/-- **4. A benign allele is never `actionable` or `affected`.** A ClinVar label
that says benign and does not say pathogenic ends the classification, whatever
the inheritance model and the zygosity. -/
theorem aBenignAlleleIsNeverActionable :
    allClassifyInputs.all (fun (e, z) =>
      !e.sig.isBenign || z == Zygosity.ref
        || classify e z == Category.benign) = true := by
  decide

theorem aBenignAlleleIsNeverActionableCount :
    (allClassifyInputs.filter (fun (e, _) => e.sig.isBenign)).length = 120 := by
  decide

/-- **9. A conflicting or uncertain label is never acted on.** It is flagged for
transparency and future reclassification, or — for a heterozygous carrier of a
recessive, benign-spectrum trait — reported as exactly that. -/
theorem anUncertainLabelIsNeverActedOn :
    allClassifyInputs.all (fun (e, z) =>
      !e.sig.isUncertain || e.sig.isBenign || z == Zygosity.ref
        || classify e z == Category.uncertain
        || classify e z == Category.carrier) = true := by
  decide

/-- **10. Every carried variant gets a category**, and a reference one is the
only thing that gets `reference`: there is no input the classifier falls
through. -/
theorem referenceIsExactlyTheUncarriedOnes :
    allClassifyInputs.all (fun (e, z) =>
      (classify e z == Category.reference) == (z == Zygosity.ref)) = true := by
  decide

/-- **12. A pathogenic allele in a gene with no inheritance model is
`actionable`.**

This states what the code does, not what it should do. `classify`'s last
pathogenic branch is reached when the panel entry gives no `inheritance` field
at all, or gives one the four comparisons do not match, and it returns
`actionable` with "clinical follow-up warranted". For a heterozygote in a gene
that turns out to be recessive that over-calls a carrier as actionable — the
safe direction clinically, but still a confident category from an annotation the
panel did not supply. Eight of the 480 inputs reach it. Downgrading it would
suppress a real alert, so which way it should go is a clinical decision this work
cannot make; it is recorded as `broken` in the ledger for the owner. -/
theorem pathogenicWithNoInheritanceModelIsActionable :
    allClassifyInputs.all (fun (e, z) =>
      !(e.sig.isPathogenic && !e.sig.isUncertain && !e.sig.isBenign
        && e.inheritance == Inheritance.other && z != Zygosity.ref)
        || classify e z == Category.actionable) = true := by
  decide

theorem pathogenicWithNoInheritanceModelIsActionableCount :
    (allClassifyInputs.filter (fun (e, z) =>
      e.sig.isPathogenic && !e.sig.isUncertain && !e.sig.isBenign
        && e.inheritance == Inheritance.other && z != Zygosity.ref)).length = 8 := by
  decide

/-! ## Resolving a genotype: `call_zygosity` -/

/-- Whether the call lies wholly in one strand reading of the site's pair. -/
def resolvable (r alt : Base) (g : Genotype) : Bool :=
  g.within r alt || g.flip.within r alt

/-- **5. A genotype that resolves on neither strand is never scored.** It comes
back `None`, and `screen` counts the locus `not_tested` and drops it, rather than
guessing a zygosity for it. -/
theorem unresolvedGenotypesAreNeverScored :
    allZygosityInputs.all (fun (r, alt, g) =>
      resolvable r alt g || callZygosity r alt g == none) = true := by
  decide

theorem unresolvedGenotypesAreNeverScoredCount :
    (allZygosityInputs.filter (fun (r, alt, g) => callZygosity r alt g == none)).length
      = 184 := by
  decide

/-- …and the converse, so rule 5 is not bought by refusing valid calls: every
genotype the site can produce on either strand is still scored. -/
theorem resolvableGenotypesAreScored :
    allZygosityInputs.all (fun (r, alt, g) =>
      !resolvable r alt g || (callZygosity r alt g).isSome) = true := by
  decide

theorem resolvableGenotypesAreScoredCount :
    (allZygosityInputs.filter (fun (r, alt, g) => resolvable r alt g)).length = 88 := by
  decide

/-- **6. A genotype is never credited with an allele the site does not carry.**
Where the call is `het` or `hom`, the reading it was scored on really contains
the alternate allele. The strand is resolved by reading the whole call on one
strand or the other, never base by base, so a call mixing a plus-strand base with
a minus-strand one is refused rather than credited with the copy it appears to
share. -/
theorem neverCreditedWithAnAlleleTheSiteDoesNotCarry :
    allZygosityInputs.all (fun (r, alt, g) =>
      match callZygosity r alt g with
      | none => true
      | some Zygosity.ref => true
      | some _ => (g.within r alt && g.has alt) || (g.flip.within r alt && g.flip.has alt))
      = true := by
  decide

theorem neverCreditedWithAnAlleleTheSiteDoesNotCarryCount :
    (allZygosityInputs.filter (fun (r, alt, g) =>
      callZygosity r alt g == some Zygosity.het
        || callZygosity r alt g == some Zygosity.hom)).length = 68 := by
  decide

/-- **7. A call that is not exactly two bases is refused, not truncated.**
`call_zygosity` used to test `len(g) < 2`, so a three-allele field was cut down
to its first two characters: `"CCT"` at a C/T locus came back `ref`, dropping the
`T` allele in silence, and `"TTT"` at a T/C locus came back `ref` as well. In the
model every such field is `Genotype.noCall`. -/
theorem nonDiploidCallsAreRefused :
    (allBases.all fun r => allBases.all fun alt =>
      callZygosity r alt Genotype.noCall == none) = true := by
  decide

/-- Whether the site's two alleles are each other's complement, so that the
plus- and minus-strand readings of a genotype are the same two bases. -/
def palindromic (r alt : Base) : Bool := r == alt.comp

/-- **8. The strand conversion round-trips at every non-palindromic site.**
Complementing a reported genotype does not change the zygosity read off it, so a
chip reporting the opposite strand gets the same answer.

The palindromic exclusion is not a weakening to make the proof pass: the
statement without it was written first, `decide` refuted it, and the
counterexample is `aPalindromicSiteCannotBeStrandResolved` below. At an A/T or
C/G site nothing in the genotype distinguishes the two readings, so no code can
round-trip there; the exclusion states a real limit rather than hiding one, and
it is on the record as `prioritizer-20` in the ledger. -/
theorem strandFlipRoundTrips :
    allZygosityInputs.all (fun (r, alt, g) =>
      palindromic r alt || !resolvable r alt g
        || callZygosity r alt g == callZygosity r alt g.flip) = true := by
  decide

theorem strandFlipRoundTripsCount :
    (allZygosityInputs.filter (fun (r, alt, g) =>
      !palindromic r alt && resolvable r alt g)).length = 72 := by
  decide

/-- The counterexample to the unrestricted rule 8, and the whole of it: at a
palindromic site a homozygote's zygosity inverts under a strand flip — `AA` at an
A/T locus is `ref` and its complement `TT` is `hom` — and every disagreement in
the space is of that shape. A heterozygote is unaffected, because `AT`
complemented is `TA`. -/
theorem aPalindromicSiteCannotBeStrandResolved :
    (callZygosity Base.a Base.t (Genotype.pair Base.a Base.a) == some Zygosity.ref
      && callZygosity Base.a Base.t (Genotype.pair Base.t Base.t) == some Zygosity.hom
      && (allZygosityInputs.filter (fun (r, alt, g) =>
            (callZygosity r alt g).isSome
              && callZygosity r alt g != callZygosity r alt g.flip)).length == 8
      && allZygosityInputs.all (fun (r, alt, g) =>
            callZygosity r alt g == callZygosity r alt g.flip
              || ((callZygosity r alt g).isNone
                  || (palindromic r alt && callZygosity r alt g != some Zygosity.het))))
      = true := by
  decide

/-- **11. A degenerate panel entry whose ref and alt are the same base reports
every resolvable call as homozygous.** Nothing in `call_zygosity` rejects such an
entry; stating it is how the enumeration stays the whole product of the four
bases with themselves rather than quietly dropping the diagonal. The shipped
panel is absent, so whether it holds such a row cannot be checked here. -/
theorem aDegenerateAllelePairCallsEverythingHomozygous :
    allZygosityInputs.all (fun (r, alt, g) =>
      r != alt || g == Genotype.noCall
        || callZygosity r alt g == none
        || callZygosity r alt g == some Zygosity.hom) = true := by
  decide

/-! ## The printed order: `findings.sort` -/

/-- **13. The printed order is the ranked order.** Every findings list comes out
sorted by `(CATEGORY_RANK[category], gene)`. -/
theorem theOrderIsTheRankedOrder :
    allScreenInputs.all (fun l => isSorted (sortFindings l)) = true := by
  decide

/-- **14. Sorting loses and invents nothing.** The printed list has the same
length as the input and the same number of findings in every category, so a
re-ordering cannot drop a finding. -/
theorem sortingKeepsEveryFinding :
    allScreenInputs.all (fun l =>
      (sortFindings l).length == l.length
        && allCategories.all (fun c => countOf (sortFindings l) c == countOf l c))
      = true := by
  decide

/-- **15. Affected and actionable findings come before everything else.** The
point of the ranking is that the clinician reads the actionable ones first, so
nothing of lower priority can appear above one. -/
theorem actionableFindingsComeFirst :
    allScreenInputs.all (fun l =>
      let sorted := sortFindings l
      (List.range sorted.length).all fun i =>
        (List.range i).all fun j =>
          match sorted[j]?, sorted[i]? with
          | some a, some b => rank a.category ≤ rank b.category
          | _, _ => true) = true := by
  decide

/-- **16. The counts account for every tested locus.** `loci_tested` is
`loci_carried` plus the reference ones, so the headline cannot overstate or
understate what was screened. -/
theorem theCountsAccountForEveryTestedLocus :
    allScreenInputs.all (fun l =>
      lociTested l == lociCarried l + countOf l Category.reference) = true := by
  decide

/-- **17. The headline says an actionable finding is present exactly when one
is.** `build_headline`'s lead line is read off the same counts the list is
ranked by. -/
theorem theHeadlineMatchesTheFindings :
    allScreenInputs.all (fun l =>
      actionableFindingPresent l
        == (sortFindings l).any (fun f =>
             f.category == Category.actionable || f.category == Category.affected))
      = true := by
  decide

/-! ## Beyond the enumeration -/

/-- *(all inputs)* Sorting a list of any length gives a list of the same length,
so the printed report can never be shorter than the findings behind it. -/
theorem sortPreservesLength : ∀ l : List Finding, (sortFindings l).length = l.length := by
  intro l
  induction l with
  | nil => rfl
  | cons f rest ih =>
    have insLen : ∀ (g : Finding) (m : List Finding),
        (insert g m).length = m.length + 1 := by
      intro g m
      induction m with
      | nil => rfl
      | cons h t ih' =>
        simp only [insert]
        split
        · simp [List.length_cons, ih']
        · simp
    simp [sortFindings, insLen, ih]

/-- *(all inputs)* `rank` is injective, so two distinct categories never share a
position and the order the report prints is total rather than arbitrary among
equals. -/
theorem rankIsInjective : ∀ c d : Category, rank c = rank d → c = d := by
  intro c d h
  cases c <;> cases d <;> simp_all [rank]

end ClawBio.VariantPrioritizer
