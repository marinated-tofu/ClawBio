import ClawBio.Prs.Score

/-!
# The rules gwas-prs keeps

Each rule below was written down before it was checked, and none was weakened
to make a proof pass. Two of them turned out to be false of the shipped code;
they are not here, they are in `Findings.lean`, stated as refutations with the
counterexample exhibited.

Three kinds of claim appear:

* **Universal.** `dosageInRange`, `flipInvolutive`, `flipComplementsDosage`,
  `absentContributesNothing`, `scoredAccountsForEveryVariant`,
  `scoreOrderIndependent` and `bandMonotone` are `∀` statements over every
  genotype, every list of variants and every percentile, proved by case
  analysis, induction or `omega`. They hold past the enumerated space, so a
  future weight, panel size or percentile cannot escape them.
* **Enumerated.** The rest are `decide` over the model's finite input space,
  which `inputsComplete` pins down.
* **Conformance.** None of this means anything unless the model is the shipped
  behaviour, which `tests/formal/test_prs_conformance.py` checks by replaying
  every input here through the real Python.

Plain `decide` throughout: the kernel evaluates the proposition, so what it
accepts is a proof term for exactly the statement written down. No
`native_decide`, so the compiler stays out of the trusted base.
-/

namespace ClawBio.Prs

set_option maxRecDepth 1000000

-- ## 0. The input space

/-- 4 alleles in each of two diploid slots, plus the hemizygous spellings,
plus the rsID being absent. -/
theorem genotypeCount : allGenotypes.length = 4 * 4 + 4 + 1 := by decide

/-- Every genotype the model can express is in `allGenotypes`. Stated as a `∀`
over the type rather than a count, so no spelling can be quietly left out of
the enumeration: a new `Allele` or `Genotype` constructor breaks this first. -/
theorem genotypesComplete : ∀ g : Genotype, g ∈ allGenotypes := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> decide
  | Genotype.hemi a => cases a <;> decide
  | Genotype.absent => decide

theorem inputCount : allVariants.length = 231 := by decide

/-- The variant space is every weight against every genotype. -/
theorem inputsComplete : allVariants.length = weights.length * allGenotypes.length := by
  decide

theorem scoringCount : allScorings.length = 216 := by decide

/-- The scoring space is every ordered triple from the pool. -/
theorem scoringsComplete : allScorings.length = scorePool.length ^ 3 := by decide

theorem percentileCount : allPercentiles.length = 12 := by decide

/-- Every scoring really has three variants, so no row silently drops one. -/
theorem scoringsHaveThreeVariants :
    allScorings.all (fun vs => vs.length == 3) = true := by decide

-- ## 1. Dosage

/-- **A dosage is always 0, 1 or 2**, for every genotype spelling the model
can express, including the multi-allelic and no-call ones. Universal: proved
by case analysis on the type, not by enumeration.

This is the rule the `parse_vcf_matrix` bug in AGENTS.md broke, where `1/2`
produced 3. It holds of `compute_allele_dosage` for every genotype of at most
two allele slots — and `Findings.lean` records that the real code has no such
bound once a genotype string is longer than two characters, which a VCF
polyploid or indel call makes it. -/
theorem dosageInRange : ∀ g : Genotype, 0 ≤ dosage g ∧ dosage g ≤ 2 := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> decide
  | Genotype.hemi a => cases a <;> decide
  | Genotype.absent => decide

/-- A hemizygous genotype never reports two copies. -/
theorem hemizygousIsAtMostOne : ∀ a : Allele, dosage (Genotype.hemi a) ≤ 1 := by
  intro a; cases a <;> decide

-- ## 2. Effect-allele orientation

/-- **Flipping which allele is the effect allele twice is the identity**, for
every genotype including the ones that carry neither declared allele.
Universal. -/
theorem flipInvolutive : ∀ g : Genotype, flip (flip g) = g := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> rfl
  | Genotype.hemi a => cases a <;> rfl
  | Genotype.absent => rfl

/-- **Flipping the effect allele flips the dosage to `2 - dosage`** — for a
well-formed diploid call in the variant's own two alleles, and only for those.
Universal in the genotype.

The hypothesis is not a convenience. Dropping it makes the statement false,
and the counterexamples are exactly the cases a PRS pipeline has to get right:
a tri-allelic site, a strand flip and a no-call all have `dosage = 0` on both
orientations, so the two orientations agree instead of complementing. That
asymmetry is the shape of the defects in `Findings.lean`. -/
theorem flipComplementsDosage :
    ∀ g : Genotype, biallelicDiploid g = true → dosage (flip g) = 2 - dosage g := by
  intro g h
  match g with
  | Genotype.diploid a b =>
      cases a <;> cases b <;> simp_all [biallelicDiploid, flip, flipAllele, dosage, alleleDosage]
  | Genotype.hemi a => simp [biallelicDiploid] at h
  | Genotype.absent => simp [biallelicDiploid] at h

/-- The same thing said over the enumerated space, including the genotypes the
hypothesis excludes, so the exceptions are visible rather than hidden behind a
side condition. -/
theorem flipIsComplementExactlyOnBiallelicCalls :
    allGenotypes.all (fun g =>
      (dosage (flip g) == 2 - dosage g) == biallelicDiploid g) = true := by decide

-- ## 3. The weighted sum

/-- **A score is the sum of its per-variant contributions.** True by
definition, stated so that a later change to `score` that breaks it has to
break a theorem. -/
theorem scoreIsSumOfContributions (vs : List Variant) :
    score vs = (vs.map contribution).sum := rfl

/-- **An absent rsID contributes nothing**, whatever its weight. Universal in
the weight: this is the one thing `calculate_prs` must do with a variant the
genotype file does not carry. -/
theorem absentContributesNothing :
    ∀ w : Int, contribution { weight := w, genotype := Genotype.absent } = 0 := by
  intro w; simp [contribution, dosage]

/-- A zero weight contributes nothing whatever the genotype. -/
theorem zeroWeightContributesNothing :
    ∀ g : Genotype, contribution { weight := 0, genotype := g } = 0 := by
  intro g; simp [contribution]

/-- Lean's core has `List.Perm` but not the fact that a permutation preserves
a sum, and this project depends on nothing but core, so here it is. Proved by
induction on the permutation derivation, hence for lists of any length. -/
private theorem sum_eq_of_perm {xs ys : List Int} (h : xs.Perm ys) : xs.sum = ys.sum := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp [List.sum_cons, ih]
  | swap x y l => simp [List.sum_cons]; omega
  | trans _ _ ih₁ ih₂ => omega

/-- **A score does not depend on the order the variants arrive in.**
Universal: for *any* two lists of variants that are permutations of each
other, of any length, over any weights.

This is the claim that has to be made on `Int` rather than on `Float`. Float
addition is not associative, so the same statement about the Python's
`raw_score` is false in the last bits; the conformance test bounds that
difference instead of pretending it is zero. -/
theorem scoreOrderIndependent {vs ws : List Variant} (h : vs.Perm ws) :
    score vs = score ws :=
  sum_eq_of_perm (h.map contribution)

/-- The enumerated form: every scoring in the space agrees with its own
reversal. Redundant given the theorem above, and kept because it is the form
the conformance test replays through the Python. -/
theorem enumeratedScoringsAreOrderIndependent :
    allScorings.all (fun vs => score vs == score vs.reverse) = true := by decide

/-- **Every variant is either scored or counted as missing**, never both and
never neither, so `variants_used` and `overlap_fraction` cannot overstate how
much of the panel was actually read. Universal, by induction on the list. -/
theorem scoredAccountsForEveryVariant (vs : List Variant) :
    variantsUsed vs + variantsMissing vs = vs.length := by
  induction vs with
  | nil => rfl
  | cons v t ih =>
      simp only [variantsUsed, variantsMissing, List.filter_cons, List.length_cons] at *
      cases scored v.genotype <;> simp <;> omega

-- ## 4. What a zero dosage is allowed to mean
--
-- **A missing or no-call genotype never contributes as if it were a reference
-- homozygote without saying so.** Written as a predicate rather than a
-- theorem because it is one of the two rules the code does not keep:
-- `Findings.lean` refutes it and exhibits the counterexample. It is stated
-- here, with the rules it belongs beside, so that the file records what was
-- asked of the code and not only what the code happens to do.

/-- A variant is scored honestly when, if the pipeline counted it towards the
score and the overlap, the genotype it scored really consists of the variant's
own declared alleles. -/
def honestlyScored (g : Genotype) : Bool := !scored g || allelesConsistent g

-- ## 5. Risk bands

/-- The cutoffs the model reasons about are the ones Python actually uses. -/
theorem cutoffsMatchPython :
    riskCutoffsTenths =
      [(cutLow, "Low"), (cutAverage, "Average"), (cutElevated, "Elevated"),
       (cutHigh, "High")] := by decide

/-- **Risk bands are monotone in the percentile.** A higher percentile is
never put in a lower band. Universal over every `Int` percentile, not only the
enumerated boundary values, so a future cutoff change cannot make the mapping
non-monotone without breaking this. -/
theorem bandMonotone (p q : Int) (h : p ≤ q) : bandRank (bandOf p) ≤ bandRank (bandOf q) := by
  simp only [bandOf, cutLow, cutAverage, cutElevated]
  by_cases h₁ : p ≤ (250 : Int) <;> by_cases h₂ : p ≤ (750 : Int) <;>
    by_cases h₃ : p ≤ (950 : Int) <;> by_cases g₁ : q ≤ (250 : Int) <;>
      by_cases g₂ : q ≤ (750 : Int) <;> by_cases g₃ : q ≤ (950 : Int) <;>
        simp [h₁, h₂, h₃, g₁, g₂, g₃, bandRank] <;> omega

/-- **A percentile exactly on a cutoff lands on the lower side.** Python's
`_assign_risk_category` tests `percentile <= threshold`, so 25.0 is "Low" and
95.0 is "Elevated", not "High". Stated on the named constants so it tracks a
change to `RISK_CATEGORIES`. -/
theorem cutoffsLandOnTheLowerBand :
    bandOf cutLow = Band.low ∧ bandOf (cutLow + 1) = Band.average ∧
    bandOf cutAverage = Band.average ∧ bandOf (cutAverage + 1) = Band.elevated ∧
    bandOf cutElevated = Band.elevated ∧ bandOf (cutElevated + 1) = Band.high := by
  decide

/-- The enumerated percentiles, for the conformance test to replay. Every one
of them lands in the band the chain of cutoffs says it should. -/
theorem enumeratedPercentilesFollowTheCutoffs :
    allPercentiles.all (fun p =>
      bandOf p == (if p ≤ 250 then Band.low
                   else if p ≤ 750 then Band.average
                   else if p ≤ 950 then Band.elevated
                   else Band.high)) = true := by decide

/-- The top of the range is "High" and the bottom is "Low", so the mapping
covers the whole percentile scale. -/
theorem bandsCoverTheScale : bandOf 0 = Band.low ∧ bandOf 1000 = Band.high := by decide

end ClawBio.Prs
