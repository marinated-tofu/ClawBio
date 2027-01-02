import ClawBio.Acmg.Combine
import ClawBio.Acmg.Thresholds

/-!
# The twelve automatable ACMG criteria, in Lean

A mirror of `evaluate_criteria` in
`skills/clinical-variant-reporter/acmg_engine.py` and of the twelve `_eval_*`
functions beneath it: BA1, BS1, PM2, PVS1, PS1, PM1, PM4, PP3, PP5, BP4, BP6
and BP7. `Combine.lean` mirrors `classify`, which reads the tally these
produce and nothing else.

Every number is an `Int` in fixed units, as `formal/README.md` requires:

| quantity | unit | example |
|---|---|---|
| gnomAD allele frequency | millionths | `50000` is 5%, the BA1 threshold |
| CADD PHRED | tenths | `253` is 25.3, the PP3 threshold |
| SpliceAI max delta | hundredths | `10` is 0.10, the BP7 threshold |

The thresholds themselves are in `Thresholds.lean`, generated from the real
Python by `formal/scripts/export_clinical_variant_reporter.py`, so a threshold
changed in the skill reaches the proofs without being retyped.

## What is deliberately not modelled

`VariantEvidence` also carries `gnomad_af_popmax`, `hgvsc`, `hgvsp`,
`transcript` and `rsid`, which no criterion reads, and a free-text
`consequence`. The consequence enters only through the five-way `VariantKind`
below, because every `_eval_*` reads it through one `in LOF_CONSEQUENCES`-style
set membership; the conformance test picks a real SO term for each kind.
`normalize_clinvar_terms`, which parses ClinVar's separators, is string work
that the kernel cannot reduce, so `ClinVarState` carries the *meaning* of a
record -- which directional terms are present, and whether ClinVar flags it
conflicting -- and the conformance test feeds the real strings through the
real parser.
-/

namespace ClawBio.Acmg

/-- The variant classes the criteria distinguish. `other` is anything none of
the four consequence sets contains -- an intron variant, say. -/
inductive VariantKind where
  | lof
  | missense
  | synonymous
  | inframe
  | other
  deriving DecidableEq, Repr

/-- VEP's impact. Only `high` can fire PM1, so the two values are enough. -/
inductive ImpactLevel where
  | high
  | moderate
  deriving DecidableEq, Repr

/-- A ClinVar record reduced to what the rules read: which directional terms
are present, whether ClinVar flags it conflicting, and the review-star count
either side of `CLINVAR_MIN_STARS`. `ClinVarAssertion` in the Python computes
exactly these three facts from the raw string or list. -/
inductive ClinVarState where
  | absent
  | pathogenicTwoStars
  | pathogenicOneStar
  | benignTwoStars
  | benignOneStar
  | conflictingTwoStars
  | bothDirectionsTwoStars
  | uncertainTwoStars
  deriving DecidableEq, Repr

/-- `ClinVarAssertion.is_conflicting`: ClinVar's own conflicting token, or
pathogenic-family and benign-family terms present together. -/
def clinvarConflicting : ClinVarState → Bool
  | ClinVarState.conflictingTwoStars => true
  | ClinVarState.bothDirectionsTwoStars => true
  | _ => false

def clinvarHasPathogenicTerm : ClinVarState → Bool
  | ClinVarState.pathogenicTwoStars => true
  | ClinVarState.pathogenicOneStar => true
  | ClinVarState.bothDirectionsTwoStars => true
  | _ => false

def clinvarHasBenignTerm : ClinVarState → Bool
  | ClinVarState.benignTwoStars => true
  | ClinVarState.benignOneStar => true
  | ClinVarState.bothDirectionsTwoStars => true
  | _ => false

def clinvarStars : ClinVarState → Nat
  | ClinVarState.absent => 0
  | ClinVarState.pathogenicOneStar => 1
  | ClinVarState.benignOneStar => 1
  | _ => 2

/-- `ClinVarAssertion.supports_pathogenic`. -/
def clinvarSupportsPathogenic (c : ClinVarState) : Bool :=
  clinvarHasPathogenicTerm c && !clinvarConflicting c

/-- `ClinVarAssertion.supports_benign`. -/
def clinvarSupportsBenign (c : ClinVarState) : Bool :=
  clinvarHasBenignTerm c && !clinvarConflicting c

inductive Sift where
  | unknown
  | deleterious
  | tolerated
  deriving DecidableEq, Repr

inductive PolyPhen where
  | unknown
  | damaging
  | benignCall
  deriving DecidableEq, Repr

/-- The in-silico predictors, as ten named combinations of (CADD, SIFT,
PolyPhen) rather than their whole 45-way product, which would multiply the
enumerated space by four and a half for nothing: PP3 and BP4 read the three
predictors only through a count, so what matters is each predictor's own
verdict on each side of its threshold and the two mixed cases where PP3 and
BP4 fire together. The combinations are named so that the conformance test
can feed the real triple for each. -/
inductive InSilico where
  | absent
  | caddBenignSide          -- CADD 14.9: under the BP4 cutoff
  | caddBetween             -- CADD 15.0: neither rule
  | caddJustUnderPathogenic -- CADD 25.2: neither rule
  | caddPathogenicSide      -- CADD 25.3: the PP3 cutoff exactly
  | siftDeleterious
  | siftTolerated
  | polyphenDamaging
  | polyphenBenign
  | caddPathogenicSiftTolerated
  deriving DecidableEq, Repr

def caddOf : InSilico → Option Int
  | InSilico.caddBenignSide => some 149
  | InSilico.caddBetween => some 150
  | InSilico.caddJustUnderPathogenic => some 252
  | InSilico.caddPathogenicSide => some 253
  | InSilico.caddPathogenicSiftTolerated => some 253
  | _ => none

def siftOf : InSilico → Sift
  | InSilico.siftDeleterious => Sift.deleterious
  | InSilico.siftTolerated => Sift.tolerated
  | InSilico.caddPathogenicSiftTolerated => Sift.tolerated
  | _ => Sift.unknown

def polyphenOf : InSilico → PolyPhen
  | InSilico.polyphenDamaging => PolyPhen.damaging
  | InSilico.polyphenBenign => PolyPhen.benignCall
  | _ => PolyPhen.unknown

/-- One `VariantEvidence`, reduced to the fields the twelve criteria read. -/
structure Evidence where
  /-- gnomAD allele frequency in millionths; `none` is "absent from gnomAD". -/
  af : Option Int
  kind : VariantKind
  impact : ImpactLevel
  clinvar : ClinVarState
  inSilico : InSilico
  /-- SpliceAI max delta in hundredths; `none` is "not computed". -/
  splice : Option Int
  deriving DecidableEq, Repr

def isLof (e : Evidence) : Bool := e.kind == VariantKind.lof
def isMissense (e : Evidence) : Bool := e.kind == VariantKind.missense
def isSynonymous (e : Evidence) : Bool := e.kind == VariantKind.synonymous
def isInframe (e : Evidence) : Bool := e.kind == VariantKind.inframe

/-- BA1: `gnomad_af is not None and gnomad_af > THRESHOLD_BA1_AF`. -/
def ba1 (e : Evidence) : Bool :=
  match e.af with
  | none => false
  | some a => a > ba1Af

/-- BS1: `gnomad_af is not None and gnomad_af > THRESHOLD_BS1_AF`. -/
def bs1 (e : Evidence) : Bool :=
  match e.af with
  | none => false
  | some a => a > bs1Af

/-- PM2: absent from gnomAD, or below the dominant-inheritance cutoff.
`_eval_pm2` returns `triggered=True` for an absent frequency. -/
def pm2 (e : Evidence) : Bool :=
  match e.af with
  | none => true
  | some a => a < pm2Af

/-- PVS1: a null variant. -/
def pvs1 (e : Evidence) : Bool := isLof e

/-- PS1: the same amino-acid change is Pathogenic in ClinVar with enough
review stars. -/
def ps1 (e : Evidence) : Bool :=
  isMissense e && clinvarSupportsPathogenic e.clinvar
    && clinvarMinStars ≤ clinvarStars e.clinvar

/-- PM1: a missense variant VEP calls HIGH impact. -/
def pm1 (e : Evidence) : Bool := isMissense e && e.impact == ImpactLevel.high

/-- PM4: an in-frame length change or a stop-loss. -/
def pm4 (e : Evidence) : Bool := isInframe e

/-- How many of the three predictors support a deleterious effect. -/
def pp3Support (e : Evidence) : Nat :=
  (match caddOf e.inSilico with
   | some c => if c ≥ caddPathogenic then 1 else 0
   | none => 0)
  + (if siftOf e.inSilico == Sift.deleterious then 1 else 0)
  + (if polyphenOf e.inSilico == PolyPhen.damaging then 1 else 0)

/-- How many of the three predictors suggest no impact. -/
def bp4Support (e : Evidence) : Nat :=
  (match caddOf e.inSilico with
   | some c => if c < caddBenign then 1 else 0
   | none => 0)
  + (if siftOf e.inSilico == Sift.tolerated then 1 else 0)
  + (if polyphenOf e.inSilico == PolyPhen.benignCall then 1 else 0)

/-- PP3: at least one predictor supports a deleterious effect **and** the
variant is missense. The second conjunct is in the Python and is what stops a
CADD score alone from supporting a non-coding variant. -/
def pp3 (e : Evidence) : Bool := 1 ≤ pp3Support e && isMissense e

/-- PP5: ClinVar reports pathogenic with enough review stars. -/
def pp5 (e : Evidence) : Bool :=
  clinvarSupportsPathogenic e.clinvar && clinvarMinStars ≤ clinvarStars e.clinvar

/-- BP4: at least one predictor suggests no impact. Unlike PP3 this carries
no missense requirement, which is the Python's. -/
def bp4 (e : Evidence) : Bool := 1 ≤ bp4Support e

/-- BP6: ClinVar reports benign with enough review stars. -/
def bp6 (e : Evidence) : Bool :=
  clinvarSupportsBenign e.clinvar && clinvarMinStars ≤ clinvarStars e.clinvar

/-- BP7: a synonymous variant with no predicted splice impact. An absent
SpliceAI delta counts as no impact, which is the Python's `is None or`. -/
def bp7 (e : Evidence) : Bool :=
  isSynonymous e && (match e.splice with
                     | none => true
                     | some s => s < spliceNoImpact)

/-- The tally `classify` reads, built exactly as the Python builds it: each
triggered criterion counted once at its own strength. -/
def tallyOf (e : Evidence) : Tally :=
  { pvs := if pvs1 e then 1 else 0
    ps := if ps1 e then 1 else 0
    pm := (if pm2 e then 1 else 0) + (if pm1 e then 1 else 0) + (if pm4 e then 1 else 0)
    pp := (if pp3 e then 1 else 0) + (if pp5 e then 1 else 0)
    ba := if ba1 e then 1 else 0
    bs := if bs1 e then 1 else 0
    bp := (if bp4 e then 1 else 0) + (if bp6 e then 1 else 0) + (if bp7 e then 1 else 0) }

/-- `classify_variant`'s classification for one variant. -/
def classOf (e : Evidence) : AcmgClass := classify (tallyOf e)

def rankOf (e : Evidence) : Nat := rank (classOf e)

-- The enumerated evidence space.

/-- gnomAD allele frequencies in millionths: absent, zero, and each side of
the PM2, BS1 and BA1 thresholds. Every frequency test in the engine is one
comparison against one of these three constants, so no value between two
neighbours here can change any criterion. -/
def afValues : List (Option Int) :=
  [none, some 0, some 99, some 100, some 10000, some 10001, some 50001]

def kindValues : List VariantKind :=
  [VariantKind.lof, VariantKind.missense, VariantKind.synonymous,
   VariantKind.inframe, VariantKind.other]

def impactValues : List ImpactLevel := [ImpactLevel.high, ImpactLevel.moderate]

def clinvarValues : List ClinVarState :=
  [ClinVarState.absent, ClinVarState.pathogenicTwoStars, ClinVarState.pathogenicOneStar,
   ClinVarState.benignTwoStars, ClinVarState.benignOneStar, ClinVarState.conflictingTwoStars,
   ClinVarState.bothDirectionsTwoStars, ClinVarState.uncertainTwoStars]

def inSilicoValues : List InSilico :=
  [InSilico.absent, InSilico.caddBenignSide, InSilico.caddBetween,
   InSilico.caddJustUnderPathogenic, InSilico.caddPathogenicSide,
   InSilico.siftDeleterious, InSilico.siftTolerated, InSilico.polyphenDamaging,
   InSilico.polyphenBenign, InSilico.caddPathogenicSiftTolerated]

/-- SpliceAI max delta in hundredths: not computed, and each side of 0.10. -/
def spliceValues : List (Option Int) := [none, some 9, some 10]


/-- The enumerated space as a nested fold rather than a materialised list.
`decide` over a 16,800-element `List Evidence` makes the kernel allocate every
structure at once and was killed for memory on this machine; visiting the same
leaves with `List.all` releases each as it goes. The same eight value lists
drive both, and `allEvidence` below is the list form, used only by the JSON
emitter, which runs compiled. -/
def Evidence.all (p : Evidence → Bool) : Bool :=
  afValues.all fun af =>
    kindValues.all fun kind =>
      impactValues.all fun impact =>
        clinvarValues.all fun clinvar =>
          inSilicoValues.all fun inSilico =>
            spliceValues.all fun splice =>
              p { af, kind, impact, clinvar, inSilico, splice }

def Evidence.any (p : Evidence → Bool) : Bool :=
  afValues.any fun af =>
    kindValues.any fun kind =>
      impactValues.any fun impact =>
        clinvarValues.any fun clinvar =>
          inSilicoValues.any fun inSilico =>
            spliceValues.any fun splice =>
              p { af, kind, impact, clinvar, inSilico, splice }

/-- How many leaves `Evidence.all` visits: the same six-deep nesting with the
predicate replaced by a tally, so it counts the leaves of the same tree. -/
def Evidence.count : Nat :=
  (afValues.map fun _ =>
    (kindValues.map fun _ =>
      (impactValues.map fun _ =>
        (clinvarValues.map fun _ =>
          (inSilicoValues.map fun _ => spliceValues.length).sum).sum).sum).sum).sum

def allEvidence : List Evidence :=
  afValues.flatMap fun af =>
    kindValues.flatMap fun kind =>
      impactValues.flatMap fun impact =>
        clinvarValues.flatMap fun clinvar =>
          inSilicoValues.flatMap fun inSilico =>
            spliceValues.map fun splice =>
              { af, kind, impact, clinvar, inSilico, splice }

end ClawBio.Acmg
