import ClawBio.VariantAnn.Priority

/-!
# The rules variant-annotation keeps

`skills/variant-annotation/variant_annotation.py` turns one VEP annotation
into a priority score, a review Tier 1-4 and a list of review reasons. Those
three are what a clinician reads off the table, so these are the claims the
code must not get wrong.

Two of them were false when they were first written down, and the Python was
corrected rather than the rules weakened. Both are now regression theorems on
the same inputs that refuted them -- see rules 3 and 5.

## Non-vacuity

`inputCount` and `inputsComplete` pin the enumerated space at 4,320, and
`uv run --no-sync python formal/scripts/export_variant_annotation.py --counts`
counts the inputs satisfying each conditional rule's hypothesis:

| rule | hypothesis | inputs satisfying it |
|---|---|---|
| `conflictingNeverBucketsPathogenic` | the ClinVar record conflicts | 1,080 of 4,320 (3 of 12 significance values) |
| `conflictingNeverReachesTier1` | the ClinVar record conflicts | 1,080 of 4,320 |
| `tier1OnlyThroughClinicalRelevance` | the row is Tier 1 | 360 of 4,320 |
| `globallyCommonIsNeverRare` | a frequency at or above 0.001 is present | 2,160 of 4,320 |
| `absentFrequencyIsNotRare` | no frequency at all | 720 of 4,320 |
| `commonVariantIsNeverTier1` | the variant is not rare | 2,880 of 4,320 |
| `rarityOnlyAddsToTheScore` | the row is rare | 1,440 of 4,320 |
| `tierRankIsMonotoneInImpact` | -- | all 4,320 rows, each against all five impacts |
| `everyTierIsReached` | -- | Tier 1 360, Tier 2 912, Tier 3 1,752, Tier 4 1,296 |
| `everyBucketIsReached` | -- | 1,080 / 1,080 / 360 / 360 / 720 / 720 |

`rarePathogenicReasonNeverSitsBesideConflicting` is the one rule whose
hypothesis is meant to be unsatisfiable, because the rule *is* "this never
happens"; it is stated as a universal over the reason list rather than as an
implication, so there is no vacuous hypothesis to count. Before the fix it was
satisfied by 120 inputs -- every rare row whose record carries a conflicting
token *and* a pathogenic term -- and a further 120 rows, the
`Benign;Pathogenic` shape, were bucketed `pathogenic_or_likely_pathogenic`
outright and so reached Tier 1 without even a `conflicting` reason beside it.
240 rows in all.

## Outside the model

Everything upstream of `gnomad_af` and `clinvar_significance`: the VEP client,
the cache, `parse_vcf`, `choose_best_annotation`'s pick order and
`extract_frequency_fields`. Finding 2 of
`formal/audits/clinical-variant-skills.md` -- a subpopulation frequency read
as the variant's gnomAD AF -- was fixed in `extract_frequency_fields` and is
carried by the skill's own Hypothesis property
`test_subpopulation_frequencies_never_replace_the_global_one`; what this model
adds is that the corrected frequency then cannot be called rare when it is
common (rule 4).
-/

namespace ClawBio.VariantAnn

set_option maxRecDepth 100000
set_option maxHeartbeats 4000000

/-! ## The enumerated space -/

theorem inputCount : Annotation.count = 4320 := by decide

/-- The space is every combination of the listed value sets. Narrowing it to
make a rule pass would have to break this first. -/
theorem inputsComplete :
    Annotation.count =
      impactValues.length * sigValues.length * afValues.length
        * outlierValues.length * severityValues.length := by
  decide

/-- Every one of the six buckets `classify_clinvar_bucket` can return is
reached by some enumerated significance value, so no branch of the ordered
match is dead. -/
theorem everyBucketIsReached :
    [Bucket.pathogenicOrLikelyPathogenic, Bucket.conflicting, Bucket.riskFactor,
     Bucket.drugResponse, Bucket.otherOrUncertain, Bucket.benignOrLikelyBenign].all
      (fun b => sigValues.any (fun s => bucket s == b)) = true := by
  decide

/-! ## Rule 1. A conflicting ClinVar record never buckets as pathogenic -/

/-- **1. A record whose submitters disagree is never bucketed
`pathogenic_or_likely_pathogenic`.** `classify_clinvar_bucket` is an ordered
first match and the conflicting test comes before the pathogenic one, so this
holds for every `Sig`, not only the enumerated ones. -/
theorem conflictingNeverBucketsPathogenic (s : Sig) (h : conflictingSig s = true) :
    bucket s ≠ Bucket.pathogenicOrLikelyPathogenic := by
  simp only [bucket, h, if_true]
  split <;> simp

/-- The hypothesis is satisfiable in both of the shapes that matter: ClinVar's
own "conflicting interpretations of pathogenicity" token, and a site where
pathogenic and benign submissions arrive together in VEP's aggregated
`clin_sig` list with no token at all. Both bucket as `conflicting`. -/
theorem bothShapesOfDisagreementAreConflicting :
    bucket Sig.conflictingInterpretations = Bucket.conflicting
      ∧ bucket Sig.conflictingInterpretationsWithPathogenic = Bucket.conflicting
      ∧ bucket Sig.benignWithPathogenic = Bucket.conflicting := by
  refine ⟨rfl, rfl, rfl⟩

/-! ## Rule 2. Tier 1 is reachable only through clinical relevance -/

/-- **2. Nothing is Tier 1 that `is_clinically_relevant` did not pass.** Tier 1
is the first branch of `compute_priority` and the only one; proved for every
annotation. 360 of the 4,320 enumerated inputs are Tier 1, so the claim is not
about an empty set. -/
theorem tier1OnlyThroughClinicalRelevance (a : Annotation) (h : tier a = Tier.tier1) :
    clinicallyRelevant a = true := by
  unfold tier at h
  repeat' split at h
  all_goals first | assumption | simp at h

/-- **2b. Tier 1 therefore means rare *and* undisputedly pathogenic.** The two
halves of `is_clinically_relevant`, unpacked, so the rule says something about
the variant rather than only about the branch order. -/
theorem tier1MeansRareAndPathogenic (a : Annotation) (h : tier a = Tier.tier1) :
    isRare a = true ∧ bucketOf a = Bucket.pathogenicOrLikelyPathogenic := by
  have hc := tier1OnlyThroughClinicalRelevance a h
  simp only [clinicallyRelevant, Bool.and_eq_true, beq_iff_eq] at hc
  exact hc

theorem everyTierIsReached :
    [Tier.tier1, Tier.tier2, Tier.tier3, Tier.tier4].all
      (fun t => Annotation.any (fun a => tier a == t)) = true := by
  decide +kernel

/-! ## Rule 3. A conflicting record never reaches Tier 1

**This rule was false.** `is_clinically_relevant` read
`has_pathogenic_clinvar` on the raw significance string instead of reading
`classify_clinvar_bucket`'s answer, so a record carrying both a conflicting
token and a pathogenic term -- ClinVar's
`Conflicting_interpretations_of_pathogenicity;Pathogenic`, and VEP's
aggregated `Benign;Pathogenic` -- was published with `clinvar_bucket`
`conflicting` and `priority_bucket` `Tier 1` on the same row, with the review
reason `rare_pathogenic_clinvar` beside the reason `conflicting`. The
headline was taken from the reading ClinVar itself disowns, which is exactly
what the sibling engine in
`skills/clinical-variant-reporter/acmg_engine.py` refuses to do
(`ClinVarAssertion.is_conflicting` withholds PS1, PP5 and BP6 on these two
shapes).

Reproduced by running the real Python, fixed in
`classify_clinvar_bucket` and `is_clinically_relevant`, and pinned by
`skills/variant-annotation/tests/test_variant_annotation.py::test_conflicting_clinvar_never_reaches_tier_1`.
The rule was not weakened. -/

/-- **3a. A conflicting record is never clinically relevant and never Tier 1.**
1,080 of the 4,320 enumerated inputs carry one. -/
theorem conflictingNeverReachesTier1 :
    Annotation.all (fun a =>
      !conflictingSig a.sig
        || (clinicallyRelevant a == false && tier a != Tier.tier1)) = true := by
  decide +kernel

/-- **3b. The reasons never contradict each other.** `rare_pathogenic_clinvar`
and `conflicting` cannot both appear on one row. Before the fix, 120 of the
4,320 inputs produced both, and a further 120 -- the `Benign;Pathogenic`
shape, which carries no conflicting token -- were bucketed
`pathogenic_or_likely_pathogenic` and reached Tier 1 with no `conflicting`
reason at all. -/
theorem rarePathogenicReasonNeverSitsBesideConflicting :
    Annotation.all (fun a =>
      !((reasons a).contains Reason.rarePathogenicClinvar
          && (reasons a).contains Reason.conflicting)) = true := by
  decide +kernel

/-- **3c. The guard is not blanket caution.** An undisputed
`Pathogenic/Likely_pathogenic` record on a rare variant still reaches Tier 1
with the `rare_pathogenic_clinvar` reason. A fix that simply stopped every
ClinVar-backed row from reaching Tier 1 would pass 3a and 3b and fail this. -/
theorem undisputedPathogenicStillReachesTier1 :
    let a : Annotation :=
      { impact := ImpactTier.high, sig := Sig.pathogenicSlashLikelyPathogenic,
        af := some 4, outlier := false, severity := 3 }
    bucketOf a = Bucket.pathogenicOrLikelyPathogenic
      ∧ clinicallyRelevant a = true
      ∧ tier a = Tier.tier1
      ∧ (reasons a).contains Reason.rarePathogenicClinvar = true := by
  refine ⟨rfl, rfl, rfl, rfl⟩

/-- **3d. The input that used to be miscalled**, as a regression theorem about
the corrected behaviour: `Conflicting_interpretations_of_pathogenicity;Pathogenic`
on a variant at gnomAD AF 4e-06 is `conflicting`, is not clinically relevant,
is not Tier 1, and says so in its reasons. -/
theorem conflictingWithPathogenicTermIsNotTier1 :
    let a : Annotation :=
      { impact := ImpactTier.high,
        sig := Sig.conflictingInterpretationsWithPathogenic,
        af := some 4, outlier := false, severity := 3 }
    bucketOf a = Bucket.conflicting
      ∧ clinicallyRelevant a = false
      ∧ tier a = Tier.tier2
      ∧ (reasons a) = [Reason.highImpact, Reason.conflicting] := by
  refine ⟨rfl, rfl, rfl, rfl⟩

/-! ## Rule 4. A globally common variant is never called rare -/

/-- **4. At or above 0.001, nothing is rare.** Proved for every `Int`
frequency, not only the enumerated ones, so a new value in the space cannot
break it. -/
theorem globallyCommonIsNeverRare (a : Annotation) (x : Int)
    (haf : a.af = some x) (h : rareAf ≤ x) : isRare a = false := by
  simp only [isRare, haf, decide_eq_false_iff_not, Int.not_lt]
  exact h

/-- **4b. An absent frequency is not rare either.** `is_rare_variant` returns
`False` for `None` rather than treating "we did not look" as "not seen". -/
theorem absentFrequencyIsNotRare (a : Annotation) (h : a.af = none) :
    isRare a = false := by
  simp [isRare, h]

/-- **4c. A common variant is therefore never Tier 1**, whatever ClinVar
says: Tier 1 needs `is_clinically_relevant`, which needs rarity. -/
theorem commonVariantIsNeverTier1 :
    Annotation.all (fun a =>
      match a.af with
      | none => tier a != Tier.tier1
      | some x => x < rareAf || tier a != Tier.tier1) = true := by
  decide +kernel

/-! ## Rule 5. A worse consequence is never triaged lower

**This rule was false too.** `compute_priority`'s Tier 2 test read
`impact_tier in {"HIGH", "MODERATE"}` and its Tier 3 test read
`impact_tier in {"LOW", "MODERATE"}`. HIGH was in the first set and not the
second, so a variant that qualified for neither Tier 1 nor Tier 2 -- a common
one whose ClinVar record is benign, say -- fell past Tier 3 to Tier 4 at HIGH
impact while the same variant at MODERATE impact stopped at Tier 3. The HIGH
row scored 77 and was labelled Tier 4 beside a row that scored 67 and was
labelled Tier 3, and the report sorts the table by the score and prints the
tier beside it.

Reproduced by running the real Python, fixed by adding `"HIGH"` to the Tier 3
set (which can only move rows up from Tier 4, never into Tier 1 or Tier 2),
and pinned by
`skills/variant-annotation/tests/test_variant_annotation.py::test_a_worse_impact_is_never_triaged_lower`. -/

/-- The impact levels in order, worst last. -/
def impactRank : ImpactTier → Nat
  | ImpactTier.unknown => 0
  | ImpactTier.modifier => 1
  | ImpactTier.low => 2
  | ImpactTier.moderate => 3
  | ImpactTier.high => 4

/-- **5a. A higher impact never lowers the priority score.** -/
theorem scoreIsMonotoneInImpact :
    Annotation.all (fun a =>
      impactValues.all fun i =>
        impactRank i < impactRank a.impact
          || score { a with impact := i } ≥ score a) = true := by
  decide +kernel

/-- **5b. A higher impact never lowers the tier.** This is the statement that
was false; it is now proved over every pair of impacts at every other input in
the space. -/
theorem tierRankIsMonotoneInImpact :
    Annotation.all (fun a =>
      impactValues.all fun i =>
        impactRank i < impactRank a.impact
          || tierRankOf { a with impact := i } ≥ tierRankOf a) = true := by
  decide +kernel

/-- **5c. The number and the label agree about the order.** Among two
readings of the same variant that differ only in impact, the one with the
higher score never carries the lower tier. The unrestricted form of this --
every row against every other -- is **not** claimed and is false: the score
carries a +20 rarity bonus that the tier reads only in combination with the
impact, so a rare MODIFIER variant scores 67 at Tier 4 beside a common LOW
variant scoring 57 at Tier 3. Those are two different variants and the tier
was never a function of the score. What it must not do is disagree with the
score about the same variant seen at a worse impact. -/
theorem tierAgreesWithTheScoreOrder :
    Annotation.all (fun a =>
      impactValues.all fun i =>
        impactValues.all fun j =>
          score { a with impact := i } ≤ score { a with impact := j }
            || tierRankOf { a with impact := i } ≥ tierRankOf { a with impact := j }) = true := by
  decide +kernel

/-- **5d. A more severe consequence never lowers the score.** `severityScore`
is `40 - min(rank, 40)`, so a lower rank is a higher score, capped. -/
theorem scoreIsMonotoneInSeverity (r r' : Nat) (h : r ≤ r') :
    severityScore r' ≤ severityScore r := by
  simp only [severityScore, severityCap]
  omega

/-- **5e. Rarity never lowers the score**, and the bonus is exactly the one
`compute_priority` documents. -/
theorem rarityOnlyAddsToTheScore :
    Annotation.all (fun a =>
      afValues.all fun v =>
        !(isRare { a with af := v } && !isRare a)
          || score { a with af := v } == score a + rareBonus) = true := by
  decide +kernel

/-! ## Rule 6. Nothing falls through -/

/-- **6a. Every annotation gets one of the four tiers**, and `tierRank` places
it in 0-3. -/
theorem everyAnnotationIsTiered (a : Annotation) : tierRankOf a ≤ 3 := by
  unfold tierRankOf tier
  repeat' split
  all_goals simp [tierRank]

/-- **6b. Every significance value gets one of the six buckets**, and the
fall-through is `other_or_uncertain` rather than an empty string. -/
theorem emptySignificanceIsOtherOrUncertain : bucket Sig.absent = Bucket.otherOrUncertain := by
  rfl

/-- **6c. A pathogenic bucket never scores below a benign one.** The weights
of `CLINVAR_BUCKET_SCORES` are in the order the names claim. -/
theorem bucketScoresAreOrdered :
    bucketScore Bucket.benignOrLikelyBenign < bucketScore Bucket.otherOrUncertain
      ∧ bucketScore Bucket.otherOrUncertain < bucketScore Bucket.conflicting
      ∧ bucketScore Bucket.conflicting < bucketScore Bucket.pathogenicOrLikelyPathogenic
      ∧ bucketScore Bucket.riskFactor = bucketScore Bucket.conflicting
      ∧ bucketScore Bucket.drugResponse = bucketScore Bucket.conflicting := by
  refine ⟨by decide, by decide, by decide, rfl, rfl⟩

end ClawBio.VariantAnn
