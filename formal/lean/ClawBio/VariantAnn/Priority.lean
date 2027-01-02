import ClawBio.VariantAnn.Thresholds

/-!
# variant-annotation's priority model, in Lean

A mirror of the decision layer of `skills/variant-annotation/variant_annotation.py`:
`classify_clinvar_bucket`, `is_rare_variant`, `is_clinically_relevant`,
`review_reasons_for` and `compute_priority` -- the functions that turn one
VEP annotation into a priority score, a Tier 1-4 and the reasons a clinician
is told to review it.

Allele frequencies are `Int` in millionths, so `1000` is the 0.001 rarity
cutoff. The score and the rank are `Nat`. There is no float anywhere in this
layer of the Python either: every number in `compute_priority` is an `int`.

## Why the ClinVar significance is an inductive type and not a string

`classify_clinvar_bucket` is an ordered first match over substring and
term-set tests on a ClinVar significance string, and Lean's `String`
functions do not reduce in the kernel (`formal/README.md`). So `Sig` below
enumerates twelve real ClinVar significance values, and `features` records,
per value, the answer each of the Python's string tests gives for it. The
ordered match is then mirrored exactly over those answers, and
`tests/formal/test_variant_annotation_conformance.py` feeds the real strings
through the real `classify_clinvar_bucket` and requires the same bucket --
so a `features` row that misread its string fails the conformance test rather
than quietly holding up a proof.

## What is deliberately outside the model

VEP request batching, the cache, `parse_vcf`, `choose_best_annotation`'s pick
order, `extract_frequency_fields` (the allele-keyed frequency lookup that
finding 2 of `formal/audits/clinical-variant-skills.md` was about -- that is
carried by the skill's own Hypothesis property
`test_subpopulation_frequencies_never_replace_the_global_one`), the TSV and
Markdown writers and the figure. What is modelled is everything downstream of
`gnomad_af` and `clinvar_significance`, which is where the Tier that reaches
the clinician is decided.
-/

namespace ClawBio.VariantAnn

/-- VEP's impact, after `impact_tier` has mapped anything unrecognised to
`UNKNOWN`. -/
inductive ImpactTier where
  | high
  | moderate
  | low
  | modifier
  | unknown
  deriving DecidableEq, Repr

/-- The six ClinVar buckets `classify_clinvar_bucket` can return. -/
inductive Bucket where
  | pathogenicOrLikelyPathogenic
  | conflicting
  | riskFactor
  | drugResponse
  | otherOrUncertain
  | benignOrLikelyBenign
  deriving DecidableEq, Repr

/-- The four review tiers `compute_priority` can return. -/
inductive Tier where
  | tier1
  | tier2
  | tier3
  | tier4
  deriving DecidableEq, Repr

/-- The review reasons `review_reasons_for` can emit, in the order it emits
them. -/
inductive Reason where
  | rarePathogenicClinvar
  | highImpact
  | moderateImpact
  | populationFrequencyOutlier
  | riskFactor
  | drugResponse
  | conflicting
  deriving DecidableEq, Repr

/-- Twelve real ClinVar significance values, covering each branch of
`classify_clinvar_bucket`'s ordered match and both shapes of disagreement:
ClinVar's own conflicting token, and a site where pathogenic and benign
submissions arrive together in VEP's aggregated `clin_sig` list with no token
at all. -/
inductive Sig where
  | absent
  | pathogenic
  | likelyPathogenic
  | pathogenicSlashLikelyPathogenic
  | benign
  | likelyBenign
  | uncertainSignificance
  | conflictingInterpretations
  | conflictingInterpretationsWithPathogenic
  | benignWithPathogenic
  | riskFactor
  | drugResponse
  deriving DecidableEq, Repr

/-- The answers the Python's string tests give for one significance value.
`pathogenicTerm` is `has_pathogenic_clinvar`, `benignTerm` is
`has_benign_clinvar` -- both term-set tests after splitting on `;` and `/` --
while `conflictToken`, `benignSubstring`, `riskFactorText` and
`drugResponseText` are the plain `in lowered` substring tests. -/
structure Features where
  empty : Bool
  pathogenicTerm : Bool
  benignTerm : Bool
  conflictToken : Bool
  benignSubstring : Bool
  riskFactorText : Bool
  drugResponseText : Bool
  deriving DecidableEq, Repr

def features : Sig → Features
  | Sig.absent =>
      { empty := true, pathogenicTerm := false, benignTerm := false,
        conflictToken := false, benignSubstring := false,
        riskFactorText := false, drugResponseText := false }
  | Sig.pathogenic =>
      { empty := false, pathogenicTerm := true, benignTerm := false,
        conflictToken := false, benignSubstring := false,
        riskFactorText := false, drugResponseText := false }
  | Sig.likelyPathogenic =>
      { empty := false, pathogenicTerm := true, benignTerm := false,
        conflictToken := false, benignSubstring := false,
        riskFactorText := false, drugResponseText := false }
  | Sig.pathogenicSlashLikelyPathogenic =>
      { empty := false, pathogenicTerm := true, benignTerm := false,
        conflictToken := false, benignSubstring := false,
        riskFactorText := false, drugResponseText := false }
  | Sig.benign =>
      { empty := false, pathogenicTerm := false, benignTerm := true,
        conflictToken := false, benignSubstring := true,
        riskFactorText := false, drugResponseText := false }
  | Sig.likelyBenign =>
      { empty := false, pathogenicTerm := false, benignTerm := true,
        conflictToken := false, benignSubstring := true,
        riskFactorText := false, drugResponseText := false }
  | Sig.uncertainSignificance =>
      { empty := false, pathogenicTerm := false, benignTerm := false,
        conflictToken := false, benignSubstring := false,
        riskFactorText := false, drugResponseText := false }
  | Sig.conflictingInterpretations =>
      { empty := false, pathogenicTerm := false, benignTerm := false,
        conflictToken := true, benignSubstring := false,
        riskFactorText := false, drugResponseText := false }
  | Sig.conflictingInterpretationsWithPathogenic =>
      { empty := false, pathogenicTerm := true, benignTerm := false,
        conflictToken := true, benignSubstring := false,
        riskFactorText := false, drugResponseText := false }
  | Sig.benignWithPathogenic =>
      { empty := false, pathogenicTerm := true, benignTerm := true,
        conflictToken := false, benignSubstring := true,
        riskFactorText := false, drugResponseText := false }
  | Sig.riskFactor =>
      { empty := false, pathogenicTerm := false, benignTerm := false,
        conflictToken := false, benignSubstring := false,
        riskFactorText := true, drugResponseText := false }
  | Sig.drugResponse =>
      { empty := false, pathogenicTerm := false, benignTerm := false,
        conflictToken := false, benignSubstring := false,
        riskFactorText := false, drugResponseText := true }

/-- `has_conflicting_clinvar`: ClinVar's own token, or pathogenic-family and
benign-family terms present together. -/
def conflictingSig (s : Sig) : Bool :=
  (features s).conflictToken || ((features s).pathogenicTerm && (features s).benignTerm)

/-- `classify_clinvar_bucket`, branch for branch and in the same order. -/
def bucket (s : Sig) : Bucket :=
  if (features s).empty then Bucket.otherOrUncertain
  else if conflictingSig s then Bucket.conflicting
  else if (features s).pathogenicTerm then Bucket.pathogenicOrLikelyPathogenic
  else if (features s).benignSubstring then Bucket.benignOrLikelyBenign
  else if (features s).riskFactorText then Bucket.riskFactor
  else if (features s).drugResponseText then Bucket.drugResponse
  else Bucket.otherOrUncertain

/-- One annotation, reduced to the fields the priority layer reads. -/
structure Annotation where
  impact : ImpactTier
  sig : Sig
  /-- gnomAD allele frequency in millionths; `none` when VEP reported none
  for the queried ALT, which is what `extract_frequency_fields` now returns
  rather than borrowing another allele's. -/
  af : Option Int
  outlier : Bool
  /-- `consequence_severity_rank`. -/
  severity : Nat
  deriving DecidableEq, Repr

/-- `is_rare_variant`. An absent frequency is not rare: the Python's
`gnomad_af is not None and`. -/
def isRare (a : Annotation) : Bool :=
  match a.af with
  | none => false
  | some x => x < rareAf

def bucketOf (a : Annotation) : Bucket := bucket a.sig

/-- `is_clinically_relevant`. The pathogenic reading comes from the bucket,
not from `has_pathogenic_clinvar`: see rule 3 in `Rules.lean`. -/
def clinicallyRelevant (a : Annotation) : Bool :=
  isRare a && bucketOf a == Bucket.pathogenicOrLikelyPathogenic

/-- `IMPACT_SCORES`, with 0 for `UNKNOWN`, which the `.get(..., 0)` supplies. -/
def impactScore : ImpactTier → Nat
  | ImpactTier.high => 4
  | ImpactTier.moderate => 3
  | ImpactTier.low => 2
  | ImpactTier.modifier => 1
  | ImpactTier.unknown => 0

/-- `CLINVAR_BUCKET_SCORES`. -/
def bucketScore : Bucket → Nat
  | Bucket.pathogenicOrLikelyPathogenic => 4
  | Bucket.conflicting => 2
  | Bucket.riskFactor => 2
  | Bucket.drugResponse => 2
  | Bucket.otherOrUncertain => 1
  | Bucket.benignOrLikelyBenign => 0

/-- `max(0, 40 - min(severity_rank, 40))`. -/
def severityScore (rank : Nat) : Nat := severityCap - min rank severityCap

/-- `compute_priority`'s score. -/
def score (a : Annotation) : Nat :=
  impactScore a.impact * impactWeight
    + bucketScore (bucketOf a) * bucketWeight
    + (if isRare a then rareBonus else 0)
    + (if a.outlier then outlierBonus else 0)
    + severityScore a.severity

/-- `review_reasons_for`, in the order it appends. -/
def reasons (a : Annotation) : List Reason :=
  (if clinicallyRelevant a then [Reason.rarePathogenicClinvar] else [])
    ++ (if a.impact == ImpactTier.high then [Reason.highImpact] else [])
    ++ (if a.impact == ImpactTier.moderate then [Reason.moderateImpact] else [])
    ++ (if a.outlier then [Reason.populationFrequencyOutlier] else [])
    ++ (match bucketOf a with
        | Bucket.riskFactor => [Reason.riskFactor]
        | Bucket.drugResponse => [Reason.drugResponse]
        | Bucket.conflicting => [Reason.conflicting]
        | _ => [])

/-- `compute_priority`'s tier, branch for branch. -/
def tier (a : Annotation) : Tier :=
  if clinicallyRelevant a then Tier.tier1
  else if (a.impact == ImpactTier.high || a.impact == ImpactTier.moderate)
      && (isRare a || bucketOf a == Bucket.conflicting
          || bucketOf a == Bucket.otherOrUncertain) then Tier.tier2
  else if bucketOf a == Bucket.riskFactor || bucketOf a == Bucket.drugResponse
      || a.impact == ImpactTier.low || a.impact == ImpactTier.moderate
      || a.impact == ImpactTier.high then Tier.tier3
  else Tier.tier4

/-- The tier as a number, highest priority first reversed, so "never a lower
priority than" is "the rank does not fall". -/
def tierRank : Tier → Nat
  | Tier.tier4 => 0
  | Tier.tier3 => 1
  | Tier.tier2 => 2
  | Tier.tier1 => 3

def tierRankOf (a : Annotation) : Nat := tierRank (tier a)

-- Names, for the JSON the conformance test reads. Nothing is proved about
-- these.

def impactName : ImpactTier → String
  | ImpactTier.high => "HIGH"
  | ImpactTier.moderate => "MODERATE"
  | ImpactTier.low => "LOW"
  | ImpactTier.modifier => "MODIFIER"
  | ImpactTier.unknown => "UNKNOWN"

def bucketName : Bucket → String
  | Bucket.pathogenicOrLikelyPathogenic => "pathogenic_or_likely_pathogenic"
  | Bucket.conflicting => "conflicting"
  | Bucket.riskFactor => "risk_factor"
  | Bucket.drugResponse => "drug_response"
  | Bucket.otherOrUncertain => "other_or_uncertain"
  | Bucket.benignOrLikelyBenign => "benign_or_likely_benign"

def tierName : Tier → String
  | Tier.tier1 => "Tier 1"
  | Tier.tier2 => "Tier 2"
  | Tier.tier3 => "Tier 3"
  | Tier.tier4 => "Tier 4"

def reasonName : Reason → String
  | Reason.rarePathogenicClinvar => "rare_pathogenic_clinvar"
  | Reason.highImpact => "high_impact"
  | Reason.moderateImpact => "moderate_impact"
  | Reason.populationFrequencyOutlier => "population_frequency_outlier"
  | Reason.riskFactor => "risk_factor"
  | Reason.drugResponse => "drug_response"
  | Reason.conflicting => "conflicting"

/-- The exact ClinVar significance string each `Sig` stands for. The
conformance test reads these back and checks the real
`classify_clinvar_bucket` agrees with `bucket`. -/
def sigText : Sig → String
  | Sig.absent => ""
  | Sig.pathogenic => "Pathogenic"
  | Sig.likelyPathogenic => "Likely_pathogenic"
  | Sig.pathogenicSlashLikelyPathogenic => "Pathogenic/Likely_pathogenic"
  | Sig.benign => "Benign"
  | Sig.likelyBenign => "Likely_benign"
  | Sig.uncertainSignificance => "Uncertain_significance"
  | Sig.conflictingInterpretations => "Conflicting_interpretations_of_pathogenicity"
  | Sig.conflictingInterpretationsWithPathogenic =>
      "Conflicting_interpretations_of_pathogenicity;Pathogenic"
  | Sig.benignWithPathogenic => "Benign;Pathogenic"
  | Sig.riskFactor => "risk_factor"
  | Sig.drugResponse => "drug_response"

-- The enumerated input space.

def impactValues : List ImpactTier :=
  [ImpactTier.high, ImpactTier.moderate, ImpactTier.low, ImpactTier.modifier,
   ImpactTier.unknown]

def sigValues : List Sig :=
  [Sig.absent, Sig.pathogenic, Sig.likelyPathogenic,
   Sig.pathogenicSlashLikelyPathogenic, Sig.benign, Sig.likelyBenign,
   Sig.uncertainSignificance, Sig.conflictingInterpretations,
   Sig.conflictingInterpretationsWithPathogenic, Sig.benignWithPathogenic,
   Sig.riskFactor, Sig.drugResponse]

/-- gnomAD allele frequencies in millionths: absent, zero, each side of the
0.001 rarity cutoff, and a globally common value. `is_rare_variant` is one
comparison against one constant, so no value between two neighbours here can
change it. -/
def afValues : List (Option Int) :=
  [none, some 0, some 999, some 1000, some 1001, some 150000]

def outlierValues : List Bool := [false, true]

/-- `consequence_severity_rank`: the most severe term, a `stop_gained`, a
missense, a synonymous, the last term of `SEVERITY_RANKING`, and the
`len(SEVERITY_INDEX) + 100` an unrecognised term gets. The last two bracket
the `min(rank, 40)` cap. -/
def severityValues : List Nat := [0, 3, 12, 21, 40, 145]

def allAnnotations : List Annotation :=
  impactValues.flatMap fun impact =>
    sigValues.flatMap fun sig =>
      afValues.flatMap fun af =>
        outlierValues.flatMap fun outlier =>
          severityValues.map fun severity =>
            { impact, sig, af, outlier, severity }

/-- The same space as a nested fold, for the proofs, so the kernel does not
hold every structure at once. -/
def Annotation.all (p : Annotation → Bool) : Bool :=
  impactValues.all fun impact =>
    sigValues.all fun sig =>
      afValues.all fun af =>
        outlierValues.all fun outlier =>
          severityValues.all fun severity =>
            p { impact, sig, af, outlier, severity }

def Annotation.any (p : Annotation → Bool) : Bool :=
  impactValues.any fun impact =>
    sigValues.any fun sig =>
      afValues.any fun af =>
        outlierValues.any fun outlier =>
          severityValues.any fun severity =>
            p { impact, sig, af, outlier, severity }

/-- How many leaves `Annotation.all` visits. -/
def Annotation.count : Nat :=
  (impactValues.map fun _ =>
    (sigValues.map fun _ =>
      (afValues.map fun _ =>
        (outlierValues.map fun _ => severityValues.length).sum).sum).sum).sum

end ClawBio.VariantAnn
