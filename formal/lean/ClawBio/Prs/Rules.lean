import ClawBio.Prs.Score

/-!
# The rules gwas-prs keeps

Each rule below was written down before it was checked, and none was weakened
to make a proof pass.

Seven of them were false when they were first stated. The Python has since
been fixed, so each is now a rule rather than a finding, and `Findings.lean`
keeps the seven counterexamples as theorems about the corrected behaviour.
The rules that were findings are marked **(was a finding)**; if one is broken
again, the proof fails rather than the record going quiet:

1. a dosage is 0, 1 or 2 -- `dosageInRange`, with `threeCopiesHaveNoDosage`
2. only a call in the variant's own alleles is scored -- `onlyACallHasADosage`,
   `unscorableContributesNothing`
3. an indel's reference copies are not effect alleles -- the same two rules;
   the conformance test replays every genotype spelled as a one-base deletion
   as well as as a SNP
4. a non-finite weight produces no band -- not provable here, it is a property
   of the file parser; `test_prs_properties.py` holds it
5, 6. the percentile covers exactly the variants that were scored --
   `percentileCoversExactlyTheScoredVariants`,
   `curatedReferenceNeedsTheWholePanel`,
   `alleleFrequencyNeedsEveryScoredVariant`
7. the band follows the percentile the report prints -- `reportedBandIsStable`

Three kinds of claim appear:

* **Universal.** Anything stated with a `∀` over `Genotype`, `List Variant`,
  `Coverage` or `Int` is proved by case analysis, induction or `omega`, so it
  holds past the enumerated space: a future weight, panel size, coverage or
  percentile cannot escape it.
* **Enumerated.** The rest are `decide` over the model's finite input spaces,
  which `inputsComplete` and its neighbours pin down.
* **Conformance.** None of this means anything unless the model is the shipped
  behaviour, which `tests/formal/test_prs_conformance.py` checks by replaying
  every input here through the real Python.

Plain `decide` throughout: the kernel evaluates the proposition, so what it
accepts is a proof term for exactly the statement written down. No
`native_decide`, so the compiler stays out of the trusted base.
-/

namespace ClawBio.Prs

set_option maxRecDepth 1000000

-- ## 0. The input spaces

/-- 4 alleles in two diploid slots, the hemizygous spellings, 4 alleles in
three slots, and the rsID being absent. -/
theorem genotypeCount : allGenotypes.length = 4 * 4 + 4 + 4 * 4 * 4 + 1 := by decide

/-- Every genotype the model can express is in `allGenotypes`. Stated as a `∀`
over the type rather than as a count, so no spelling can be quietly left out:
a new `Allele` or `Genotype` constructor breaks this first. -/
theorem genotypesComplete : ∀ g : Genotype, g ∈ allGenotypes := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> decide
  | Genotype.hemi a => cases a <;> decide
  | Genotype.triploid a b c => cases a <;> cases b <;> cases c <;> decide
  | Genotype.absent => decide

theorem inputCount : allVariants.length = 425 := by decide

/-- The variant space is every weight against every genotype. -/
theorem inputsComplete : allVariants.length = weights.length * allGenotypes.length := by
  decide

theorem scoringCount : allScorings.length = 216 := by decide

theorem scoringsComplete : allScorings.length = scorePool.length ^ 3 := by decide

theorem coverageCount : allCoverages.length = 112 := by decide

/-- The coverage space is every count triple that can actually occur, over
both reference states. Stated against the unfiltered product so the filter
cannot quietly drop a reachable case: the well-formed and the impossible
coverages together are the whole product. -/
theorem coveragesComplete :
    allCoverages.length + (allCoveragesRaw.filter (fun c => !c.wellFormed)).length
      = allCoveragesRaw.length := by decide

theorem coveragesCoverTheProduct :
    allCoveragesRaw.length = 2 * coverageCounts.length ^ 3 := by decide

theorem percentileCount : allPercentiles.length = 14 := by decide

theorem scoringsHaveThreeVariants :
    allScorings.all (fun vs => vs.length == 3) = true := by decide

-- ## 1. Dosage

/-- **1. A dosage is always 0, 1 or 2** (was a finding). Universal: proved by
case analysis on the type, not by enumeration.

`compute_allele_dosage` used to loop over the genotype string's characters
with nothing bounding the count, so `parse_vcf`'s spelling of a complete
polyploid call -- `GGG` for `GT=1/1/1` -- scored 3. Its docstring had promised
"Dosage: 0, 1, or 2" throughout. This is the `parse_vcf_matrix` bug of
AGENTS.md, where `1/2` gave 3, by a different road. -/
theorem dosageInRange : ∀ g : Genotype, ∀ d : Int, dosage g = some d → 0 ≤ d ∧ d ≤ 2 := by
  intro g d h
  match g with
  | Genotype.diploid a b =>
      cases a <;> cases b <;> simp_all [dosage, isDeclared, alleleDosage] <;> omega
  | Genotype.hemi a => cases a <;> simp_all [dosage, isDeclared, alleleDosage] <;> omega
  | Genotype.triploid a b c => simp [dosage] at h
  | Genotype.absent => simp [dosage] at h

/-- **2. More than two copies is not a genotype and has no dosage.**
Universal in all three slots: no polyploid call of any content is scored. -/
theorem threeCopiesHaveNoDosage :
    ∀ a b c : Allele, dosage (Genotype.triploid a b c) = none := by
  intro a b c; rfl

/-- **3. Exactly the calls in the variant's own alleles have a dosage**
(was a finding). Universal.

`calculate_prs` used to decide a variant was usable from `rsid in
genotype_dict` and nothing else, and never consulted `other_allele`, which
`parse_scoring_file` reads and stores. A no-call (`--`, `00`, `II`, `DD`), a
tri-allelic call and a genotype reported on the opposite strand all took the
same branch as a genuine reference homozygote: dosage 0, `status` "scored",
counted in `variants_used` and in `overlap_fraction`. -/
theorem onlyACallHasADosage : ∀ g : Genotype, (dosage g).isSome = isCall g := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> rfl
  | Genotype.hemi a => cases a <;> rfl
  | Genotype.triploid a b c => rfl
  | Genotype.absent => rfl

/-- The same thing in terms of `status`: scored means scorable, and a variant
that is present but not a call is `unscorable`, which is a third state and not
a quiet zero. Universal. -/
theorem statusFollowsTheCall :
    ∀ g : Genotype,
      status g = (if g == Genotype.absent then Status.missing
                  else if isCall g then Status.scored else Status.unscorable) := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> rfl
  | Genotype.hemi a => cases a <;> rfl
  | Genotype.triploid a b c => rfl
  | Genotype.absent => rfl

/-- A hemizygous genotype never reports two copies. -/
theorem hemizygousIsAtMostOne :
    ∀ a : Allele, ∀ d : Int, dosage (Genotype.hemi a) = some d → d ≤ 1 := by
  intro a d h
  cases a <;> simp_all [dosage, isDeclared, alleleDosage] <;> omega

-- ## 2. Effect-allele orientation

/-- **4. Flipping which allele is the effect allele twice is the identity**,
for every genotype including the ones that carry neither declared allele.
Universal. -/
theorem flipInvolutive : ∀ g : Genotype, flip (flip g) = g := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> rfl
  | Genotype.hemi a => cases a <;> rfl
  | Genotype.triploid a b c => cases a <;> cases b <;> cases c <;> rfl
  | Genotype.absent => rfl

/-- **5. Flipping the effect allele never turns a non-call into a call**, or
the reverse. Whether a genotype can be scored is a property of the genotype
and the variant's allele pair, not of which of the two is called the effect
allele. Universal. -/
theorem flipPreservesScorability :
    ∀ g : Genotype, (dosage (flip g)).isSome = (dosage g).isSome := by
  intro g
  match g with
  | Genotype.diploid a b => cases a <;> cases b <;> rfl
  | Genotype.hemi a => cases a <;> rfl
  | Genotype.triploid a b c => rfl
  | Genotype.absent => rfl

/-- **6. Flipping the effect allele flips the dosage to `2 - dosage`** -- for
a well-formed diploid call in the variant's own two alleles, and only for
those. Universal in the genotype.

The hypothesis is not a convenience. A hemizygous call carries one copy, not
two, so its two orientations sum to 1, not 2; and a genotype that is not a
call in these alleles has no dosage on either orientation. Both are below. -/
theorem flipComplementsDosage :
    ∀ g : Genotype, ∀ d : Int,
      biallelicDiploid g = true → dosage g = some d → dosage (flip g) = some (2 - d) := by
  intro g d hb hd
  match g with
  | Genotype.diploid a b =>
      cases a <;> cases b <;>
        simp_all [biallelicDiploid, flip, flipAllele, dosage, isDeclared, alleleDosage] <;>
        omega
  | Genotype.hemi a => simp [biallelicDiploid] at hb
  | Genotype.triploid a b c => simp [biallelicDiploid] at hb
  | Genotype.absent => simp [biallelicDiploid] at hb

/-- **7. A hemizygous call's two orientations share its single copy.**
Universal. -/
theorem flipSplitsTheSingleCopy :
    ∀ a : Allele, isDeclared a = true →
      (dosage (Genotype.hemi a)).getD 0 + (dosage (flip (Genotype.hemi a))).getD 0 = 1 := by
  intro a h
  cases a <;> simp_all [isDeclared, dosage, flip, flipAllele, alleleDosage]

/-- The enumerated form, including the genotypes the hypothesis of rule 6
excludes, so the exceptions are visible rather than hidden behind a side
condition: `2 - dosage` holds on exactly the biallelic diploid calls. -/
theorem flipIsComplementExactlyOnBiallelicCalls :
    allGenotypes.all (fun g =>
      (match dosage g, dosage (flip g) with
       | some d, some f => f == 2 - d
       | _, _ => false) == biallelicDiploid g) = true := by decide

-- ## 3. The weighted sum

/-- **8. A score is the sum of its per-variant contributions.** True by
definition, stated so that a later change to `score` that breaks it has to
break a theorem. -/
theorem scoreIsSumOfContributions (vs : List Variant) :
    score vs = (vs.map contribution).sum := rfl

/-- **9. A variant that was not scored contributes exactly nothing**
(was a finding), whatever its weight and whatever its genotype. Universal in
both. -/
theorem unscorableContributesNothing :
    ∀ v : Variant, dosage v.genotype = none → contribution v = 0 := by
  intro v h
  simp [contribution, h]

/-- **10. An absent rsID contributes nothing**, whatever its weight. This is
the one thing `calculate_prs` must do with a variant the genotype file does
not carry, and SKILL.md says so. Universal in the weight. -/
theorem absentContributesNothing :
    ∀ w : Int, contribution { weight := w, genotype := Genotype.absent } = 0 := by
  intro w; rfl

/-- A zero weight contributes nothing whatever the genotype. -/
theorem zeroWeightContributesNothing :
    ∀ g : Genotype, contribution { weight := 0, genotype := g } = 0 := by
  intro g
  simp only [contribution]
  cases dosage g <;> simp

/-- Lean's core has `List.Perm` but not the fact that a permutation preserves
a sum, and this project depends on nothing but core, so here it is. Proved by
induction on the permutation derivation, hence for lists of any length. -/
private theorem sum_eq_of_perm {xs ys : List Int} (h : xs.Perm ys) : xs.sum = ys.sum := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp [List.sum_cons, ih]
  | swap x y l => simp [List.sum_cons]; omega
  | trans _ _ ih₁ ih₂ => omega

/-- **11. A score does not depend on the order the variants arrive in.**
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

/-- **12. Every variant is scored, missing or unscorable** -- exactly one of
the three, never two and never none. Universal, by induction on the list.

This is what keeps `variants_used` and `overlap_fraction` from overstating how
much of the panel was read: the three counts add up to the whole file, so a
variant cannot be dropped from the denominator. -/
theorem everyVariantHasExactlyOneStatus (vs : List Variant) :
    variantsUsed vs + variantsUnscorable vs + variantsMissing vs = vs.length := by
  induction vs with
  | nil => rfl
  | cons v t ih =>
      simp only [variantsUsed, variantsUnscorable, variantsMissing, List.filter_cons,
        List.length_cons] at *
      cases status v.genotype <;> simp <;> omega

/-- **13. Coverage never exceeds the panel.** Universal. -/
theorem usedNeverExceedsTotal (vs : List Variant) : variantsUsed vs ≤ vs.length := by
  have := everyVariantHasExactlyOneStatus vs
  omega

-- ## 4. What a percentile is allowed to be computed from

/-- **14. A reported percentile is built from exactly the variants that were
scored** (was a finding). Universal over every coverage.

Tier 2 used to sum its expected score and variance over whichever rows of the
file carried an allele frequency, scored or not. With 3 of 77 frequencies
present the z-score came out at 135.591 and the percentile at 100.0, "High";
with every frequency present but only 8 of 77 variants genotyped, eight
homozygous effect-allele calls -- the highest-risk genotype available -- came
out at the 0.0th percentile, "Low". -/
theorem percentileCoversExactlyTheScoredVariants :
    ∀ c : Coverage, pctMethod c ≠ PctMethod.unavailable →
      variantsInDistribution c = c.nScored := by
  intro c h
  have hc : pctMethod c = PctMethod.curatedReference
      ∨ pctMethod c = PctMethod.alleleFrequency := by
    cases hm : pctMethod c
    · exact Or.inl rfl
    · exact Or.inr rfl
    · exact absurd hm h
  rcases hc with hm | hm <;> simp [variantsInDistribution, hm]

/-- `pctMethod` is a chain of four conditions, so each answer is pinned down
by exactly which of them hold. These two lemmas say so once, and the rules
below read off them rather than unfolding the chain again. -/
theorem pctMethodCuratedIff (c : Coverage) :
    pctMethod c = PctMethod.curatedReference ↔
      (c.nScored ≠ 0 ∧ c.hasCurated = true ∧ c.nScored = c.nTotal) := by
  unfold pctMethod
  iterate 4 all_goals try split
  all_goals simp_all
  all_goals omega

theorem pctMethodFrequencyIff (c : Coverage) :
    pctMethod c = PctMethod.alleleFrequency ↔
      (c.nScored ≠ 0 ∧ c.nScored ≤ c.nWithFreq
        ∧ minVariantsForNormalApprox ≤ c.nScored
        ∧ ¬(c.hasCurated = true ∧ c.nScored = c.nTotal)) := by
  unfold pctMethod
  iterate 4 all_goals try split
  all_goals simp_all
  all_goals omega

/-- **15. The curated reference distribution is used only on a whole panel**
(was a finding). Universal.

The curated mean and SD describe the full panel, so a partial score placed in
them is biased downwards by the weight of whatever is missing -- the same
error as rule 14, one tier up. -/
theorem curatedReferenceNeedsTheWholePanel :
    ∀ c : Coverage, pctMethod c = PctMethod.curatedReference →
      c.nScored = c.nTotal ∧ c.hasCurated = true := by
  intro c h
  have := (pctMethodCuratedIff c).mp h
  exact ⟨this.2.2, this.2.1⟩

/-- **16. The allele-frequency tier needs a frequency for every scored
variant** (was a finding), and at least three of them. Universal over every
well-formed coverage. -/
theorem alleleFrequencyNeedsEveryScoredVariant :
    ∀ c : Coverage, c.wellFormed = true → pctMethod c = PctMethod.alleleFrequency →
      c.nWithFreq = c.nScored ∧ c.nScored ≥ minVariantsForNormalApprox := by
  intro c hw h
  simp only [Coverage.wellFormed, Bool.and_eq_true, decide_eq_true_eq] at hw
  have hm := (pctMethodFrequencyIff c).mp h
  exact ⟨Nat.le_antisymm hw.2 hm.2.1, hm.2.2.1⟩

/-- **17. No percentile at all when nothing was scored.** Universal. -/
theorem nothingScoredMeansNoPercentile :
    ∀ c : Coverage, c.nScored = 0 → pctMethod c = PctMethod.unavailable := by
  intro c h
  simp [pctMethod, h]

/-- The enumerated form, for the conformance test to replay: every coverage in
the space picks the tier the rules above describe. -/
theorem coveragesFollowTheTierRules :
    allCoverages.all (fun c =>
      match pctMethod c with
      | PctMethod.curatedReference => c.hasCurated && c.nScored == c.nTotal && c.nScored > 0
      | PctMethod.alleleFrequency =>
          c.nWithFreq == c.nScored && c.nScored ≥ minVariantsForNormalApprox
      | PctMethod.unavailable =>
          c.nScored == 0 || c.nWithFreq < c.nScored
            || c.nScored < minVariantsForNormalApprox) = true := by decide

-- ## 5. Risk bands

/-- The cutoffs the model reasons about are the ones Python actually uses. -/
theorem cutoffsMatchPython :
    riskCutoffsTenths =
      [(cutLow, "Low"), (cutAverage, "Average"), (cutElevated, "Elevated"),
       (cutHigh, "High")] := by decide

/-- **18. Risk bands are monotone in the percentile.** A higher percentile is
never put in a lower band. Universal over every `Int` percentile, not only the
enumerated boundary values, so a future cutoff change cannot make the mapping
non-monotone without breaking this. -/
theorem bandMonotone (p q : Int) (h : p ≤ q) : bandRank (bandOf p) ≤ bandRank (bandOf q) := by
  simp only [bandOf, cutLow, cutAverage, cutElevated]
  by_cases h₁ : p ≤ (250 : Int) <;> by_cases h₂ : p ≤ (750 : Int) <;>
    by_cases h₃ : p ≤ (950 : Int) <;> by_cases g₁ : q ≤ (250 : Int) <;>
      by_cases g₂ : q ≤ (750 : Int) <;> by_cases g₃ : q ≤ (950 : Int) <;>
        simp [h₁, h₂, h₃, g₁, g₂, g₃, bandRank] <;> omega

/-- **19. A percentile exactly on a cutoff lands on the lower side.** Python's
`_assign_risk_category` tests `percentile <= threshold`, so 25.0 is "Low" and
95.0 is "Elevated", not "High". Stated on the named constants so it tracks a
change to `RISK_CATEGORIES`. -/
theorem cutoffsLandOnTheLowerBand :
    bandOf cutLow = Band.low ∧ bandOf (cutLow + 1) = Band.average ∧
    bandOf cutAverage = Band.average ∧ bandOf (cutAverage + 1) = Band.elevated ∧
    bandOf cutElevated = Band.elevated ∧ bandOf (cutElevated + 1) = Band.high := by
  decide

/-- **20. The band is determined by the percentile the report prints**
(was a finding). Universal over every pair of percentiles.

`estimate_percentile` reported `round(pct, 1)` and passed the *unrounded*
`pct` to `_assign_risk_category`, so 94.96 and 95.04 both printed "95.0" with
the bands "Elevated" and "High". The model now reads the band off the rounded
value, which makes this true by construction here; what the conformance test
adds is that the Python does the same. -/
theorem reportedBandIsStable :
    ∀ p q : Int, roundToTenths p = roundToTenths q → reportedBand p = reportedBand q := by
  intro p q h
  simp only [reportedBand, h]

/-- The two pairs that used to disagree, and the side they land on. -/
theorem theOldCounterexamplesNowAgree :
    reportedBand 9496 = Band.elevated ∧ reportedBand 9504 = Band.elevated ∧
    reportedBand 2496 = Band.low ∧ reportedBand 2504 = Band.low := by decide

/-- The enumerated percentiles, for the conformance test to replay. -/
theorem enumeratedPercentilesFollowTheCutoffs :
    allPercentiles.all (fun p =>
      let t := roundToTenths p
      reportedBand p == (if t ≤ 250 then Band.low
                         else if t ≤ 750 then Band.average
                         else if t ≤ 950 then Band.elevated
                         else Band.high)) = true := by decide

/-- The top of the range is "High" and the bottom is "Low", so the mapping
covers the whole percentile scale. -/
theorem bandsCoverTheScale :
    reportedBand 0 = Band.low ∧ reportedBand 10000 = Band.high := by decide

end ClawBio.Prs
