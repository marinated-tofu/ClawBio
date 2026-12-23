import ClawBio.Prs.Generated

/-!
# The gwas-prs scoring core, in Lean

A mirror of the arithmetic in `skills/gwas-prs/gwas_prs.py`: how a genotype
becomes an allele dosage (`decode_dosage` / `compute_allele_dosage`), how
dosages and weights become a raw polygenic score (`calculate_prs`), which
percentile tier may answer (`estimate_percentile`), and how a percentile
becomes a risk band (`_assign_risk_category` over `RISK_CATEGORIES`).

## What is in and what is out

Modelled: `decode_dosage`, the `sum(weight * dosage)` of `calculate_prs` with
its scored / missing / unscorable bookkeeping, the tier choice and coverage
rule of `estimate_percentile`, and `_assign_risk_category` including the
rounding that precedes it.

Not modelled: `parse_scoring_file`, `load_genotypes` and the rest of the I/O,
and `_percentile_from_z` (an `erf`, which has no exact integer counterpart).
The genotype *spellings* are deliberately not modelled as strings either:
Lean's `String` functions are well-founded recursive and do not reduce in the
kernel, so a `decide` over them would not close. A genotype here is an
inductive list of abstract alleles, and
`tests/formal/test_prs_conformance.py` spells each one two ways -- a plain SNP
(`effect = "A"`, `other = "G"`) and a one-base deletion written with its
anchor base (`effect = "A"`, `other = "AT"`) -- and checks the real Python
agrees on every one.

One case the abstract model cannot express: `decode_dosage` also answers None
when one allele is a *prefix* of the other and two readings of the genotype
disagree on the dosage (effect `A`, other `AA`, genotype `AA`). That is a
property of the spellings, not of the alleles, so it is covered by the
Hypothesis properties in `skills/gwas-prs/tests/test_prs_properties.py`
instead. Neither spelling scheme used by the conformance test is ambiguous,
and if one were, the conformance test would fail rather than pass quietly.

## Units

Weights and scores are `Int` in micro-units, 1e-6 of a log-odds unit, exported
from the Python by `formal/scripts/export_prs.py`. Percentiles are `Int` in
hundredths of a percent, one digit finer than the report prints, so the
rounding that `estimate_percentile` does before it assigns a band is itself in
the model. Floats are kept out on purpose: float addition is not associative,
so the order-independence theorem in `Rules.lean` would be false if stated
over `Float`, and stating it over `Int` and separately bounding the float
error in the conformance test says what is actually true.
-/

namespace ClawBio.Prs

/-- An allele as the scoring file labels it, not as a base. `third` is any
allele that is neither the effect nor the other allele: a tri-allelic site, or
a genotype reported on the opposite strand. `noCall` is a non-base character
in the genotype slot (`-`, `0`, or 23andMe's `I`/`D` indel spellings).

The point of naming these is that `decode_dosage` now distinguishes them. It
used to compare characters, which gave it no way to. -/
inductive Allele where
  | effect
  | other
  | third
  | noCall
  deriving DecidableEq, Repr

/-- A genotype as it reaches `decode_dosage`. `absent` is the rsID not
appearing in the genotype file at all, which `calculate_prs` handles on
another branch. `hemi` is the single-allele hemizygous case (chrX in males,
chrY, chrM). `triploid` is what `clawbio.common.parsers.parse_vcf` spells for
a complete polyploid call such as `GT=1/1/1`, which it supports on purpose;
three copies is not a diploid genotype and has no dosage. -/
inductive Genotype where
  | diploid (a b : Allele)
  | hemi (a : Allele)
  | triploid (a b c : Allele)
  | absent
  deriving DecidableEq, Repr

/-- Whether an allele is one of the two the variant declares. -/
def isDeclared : Allele → Bool
  | Allele.effect => true
  | Allele.other => true
  | _ => false

def alleleDosage : Allele → Int
  | Allele.effect => 1
  | _ => 0

/-- `decode_dosage(genotype, effect_allele, other_allele)`, as a dosage or
nothing.

`none` means "not scored", never "dosage 0". `calculate_prs` keeps those
variants out of `variants_used` and out of `overlap_fraction`: a variant that
was read but could not be scored is not coverage. -/
def dosage : Genotype → Option Int
  | Genotype.diploid a b =>
      if isDeclared a && isDeclared b then some (alleleDosage a + alleleDosage b)
      else none
  | Genotype.hemi a => if isDeclared a then some (alleleDosage a) else none
  | Genotype.triploid _ _ _ => none
  | Genotype.absent => none

/-- The three states of `per_variant["status"]`. -/
inductive Status where
  | scored
  | unscorable
  | missing
  deriving DecidableEq, Repr

def status : Genotype → Status
  | Genotype.absent => Status.missing
  | g => if (dosage g).isSome then Status.scored else Status.unscorable

/-- Swap which of the two declared alleles is the effect allele: in the Python,
calling `decode_dosage` with the effect and other alleles exchanged. The
genotype is untouched, which is why `third` and `noCall` are untouched here. -/
def flipAllele : Allele → Allele
  | Allele.effect => Allele.other
  | Allele.other => Allele.effect
  | a => a

def flip : Genotype → Genotype
  | Genotype.diploid a b => Genotype.diploid (flipAllele a) (flipAllele b)
  | Genotype.hemi a => Genotype.hemi (flipAllele a)
  | Genotype.triploid a b c =>
      Genotype.triploid (flipAllele a) (flipAllele b) (flipAllele c)
  | Genotype.absent => Genotype.absent

/-- A well-formed diploid call in the variant's own two alleles: exactly the
case in which both "dosage" and "2 - dosage" are meaningful. -/
def biallelicDiploid : Genotype → Bool
  | Genotype.diploid a b => isDeclared a && isDeclared b
  | _ => false

/-- Every allele present is one the variant declares, and there are at most
two of them. A genotype that fails this is not a call in these alleles. -/
def isCall : Genotype → Bool
  | Genotype.diploid a b => isDeclared a && isDeclared b
  | Genotype.hemi a => isDeclared a
  | Genotype.triploid _ _ _ => false
  | Genotype.absent => false

/-- A variant as `calculate_prs` sees it: one weight, one genotype. -/
structure Variant where
  weight : Int
  genotype : Genotype
  deriving DecidableEq, Repr

/-- One row's contribution to the raw score, in micro-units. A variant that
was not scored contributes exactly nothing. -/
def contribution (v : Variant) : Int :=
  match dosage v.genotype with
  | some d => v.weight * d
  | none => 0

/-- `raw_score = sum(weight * dosage)` over the scored variants, in
micro-units. -/
def score (vs : List Variant) : Int := (vs.map contribution).sum

def variantsUsed (vs : List Variant) : Nat :=
  (vs.filter (fun v => status v.genotype == Status.scored)).length

def variantsUnscorable (vs : List Variant) : Nat :=
  (vs.filter (fun v => status v.genotype == Status.unscorable)).length

def variantsMissing (vs : List Variant) : Nat :=
  (vs.filter (fun v => status v.genotype == Status.missing)).length

-- ## Which percentile tier may answer
--
-- `estimate_percentile` chooses a tier from how much of the panel was scored
-- and what reference the score has. The choice is pure arithmetic on four
-- counts, so it is modelled exactly; the `erf` that turns a z-score into a
-- percentile is not.

inductive PctMethod where
  | curatedReference
  | alleleFrequency
  | unavailable
  deriving DecidableEq, Repr

/-- What `estimate_percentile` knows when it picks a tier.

* `nTotal` -- variants in the scoring file.
* `nScored` -- of those, the ones that were scored.
* `nWithFreq` -- of the **scored** ones, those carrying an effect allele
  frequency. This being counted over the scored variants rather than over the
  whole file is the fix: the old code built its distribution from whichever
  rows had a frequency, scored or not.
* `hasCurated` -- the score has a curated reference mean and SD.
-/
structure Coverage where
  nTotal : Nat
  nScored : Nat
  nWithFreq : Nat
  hasCurated : Bool
  deriving DecidableEq, Repr

/-- The coverage counts that can actually occur: the scored variants are a
subset of the file, and those with a frequency a subset of the scored. -/
def Coverage.wellFormed (c : Coverage) : Bool :=
  c.nScored ≤ c.nTotal && c.nWithFreq ≤ c.nScored

/-- `MIN_VARIANTS_FOR_NORMAL_APPROX`. -/
def minVariantsForNormalApprox : Nat := 3

/-- The tier `estimate_percentile` uses. -/
def pctMethod (c : Coverage) : PctMethod :=
  if c.nScored == 0 then PctMethod.unavailable
  else if c.hasCurated && c.nScored == c.nTotal then PctMethod.curatedReference
  else if c.nWithFreq < c.nScored then PctMethod.unavailable
  else if c.nScored < minVariantsForNormalApprox then PctMethod.unavailable
  else PctMethod.alleleFrequency

/-- `variants_in_distribution`: how many variants the reported percentile is
built from. Zero when there is no percentile. -/
def variantsInDistribution (c : Coverage) : Nat :=
  match pctMethod c with
  | PctMethod.unavailable => 0
  | _ => c.nScored

-- ## Risk bands

inductive Band where
  | low
  | average
  | elevated
  | high
  deriving DecidableEq, Repr

/-- `round(pct, 1)`, on percentiles in hundredths, giving tenths. Python
rounds halves to even; the model rounds them up. The two differ only on an
exact half, which `_percentile_from_z` reaches on a set of measure zero and
which cannot change whether the band and the printed percentile agree, since
both are read off the same rounded value. -/
def roundToTenths (p : Int) : Int := (p + 5) / 10

/-- `_assign_risk_category`, on percentiles in tenths of a percent. Python
walks `RISK_CATEGORIES` and returns the first label whose threshold the
percentile does not exceed, falling through to "High"; since the last entry is
already "High" the fallback and the last entry agree, so `cutHigh` never
separates two bands. `Rules.lean` pins the cutoffs against the generated
list. -/
def bandOf (p : Int) : Band :=
  if p ≤ cutLow then Band.low
  else if p ≤ cutAverage then Band.average
  else if p ≤ cutElevated then Band.elevated
  else Band.high

/-- The band as the report prints it: read off the *rounded* percentile, the
one the reader sees. The band used to be read off the unrounded percentile,
so 94.96 and 95.04 both printed "95.0" with the bands "Elevated" and "High". -/
def reportedBand (hundredths : Int) : Band := bandOf (roundToTenths hundredths)

/-- The bands in order, so a rule can say "no lower risk than". -/
def bandRank : Band → Nat
  | Band.low => 0
  | Band.average => 1
  | Band.elevated => 2
  | Band.high => 3

def bandName : Band → String
  | Band.low => "Low"
  | Band.average => "Average"
  | Band.elevated => "Elevated"
  | Band.high => "High"

-- ## The input spaces
--
-- Four, because the four functions take unrelated inputs. Each is replayed
-- through the real Python by tests/formal/test_prs_conformance.py.

def allAlleles : List Allele :=
  [Allele.effect, Allele.other, Allele.third, Allele.noCall]

/-- Every genotype the model can express: 4x4 diploid, 4 hemizygous, 4x4x4
triploid, and the rsID being absent. -/
def allGenotypes : List Genotype :=
  (allAlleles.flatMap fun a => allAlleles.map fun b => Genotype.diploid a b)
    ++ allAlleles.map Genotype.hemi
    ++ (allAlleles.flatMap fun a =>
          allAlleles.flatMap fun b => allAlleles.map fun c => Genotype.triploid a b c)
    ++ [Genotype.absent]

/-- Zero, one micro-unit (the smallest representable weight), a negative
weight, and two real weights of the bundled demo panel. -/
def weights : List Int := [0, 1, -250000] ++ demoWeights.take 2

def allVariants : List Variant :=
  weights.flatMap fun w => allGenotypes.map fun g => { weight := w, genotype := g }

/-- A small pool for the enumerated score rules: a reference homozygote, a
heterozygote, an effect homozygote, a no-call, a tri-allelic call and an
absent rsID, with the demo panel's largest weight and a negative one. -/
def scorePool : List Variant :=
  [{ weight := 310000, genotype := Genotype.diploid Allele.other Allele.other },
   { weight := 310000, genotype := Genotype.diploid Allele.effect Allele.other },
   { weight := 310000, genotype := Genotype.diploid Allele.effect Allele.effect },
   { weight := 310000, genotype := Genotype.diploid Allele.noCall Allele.noCall },
   { weight := -250000, genotype := Genotype.diploid Allele.effect Allele.third },
   { weight := -250000, genotype := Genotype.absent }]

/-- Every ordered triple from the pool, so the order rules compare a scoring
with its own reorderings. -/
def allScorings : List (List Variant) :=
  scorePool.flatMap fun a => scorePool.flatMap fun b => scorePool.map fun c => [a, b, c]

/-- Coverage counts around every boundary of the tier choice: empty, below and
at the three-variant minimum, full and partial panels, and frequencies present
for all, some or none of the scored variants. -/
def coverageCounts : List Nat := [0, 1, 2, 3, 4, 8]

def allCoveragesRaw : List Coverage :=
  coverageCounts.flatMap fun t =>
    coverageCounts.flatMap fun s =>
      coverageCounts.flatMap fun f =>
        [true, false].map fun hc =>
          { nTotal := t, nScored := s, nWithFreq := f, hasCurated := hc }

def allCoverages : List Coverage := allCoveragesRaw.filter Coverage.wellFormed

/-- Each risk-band cutoff in hundredths, either side of it at both the tenth
and the hundredth, and the ends of the range. The pairs 2496/2504 and
9496/9504 are the ones that used to print one percentile with two bands. -/
def allPercentiles : List Int :=
  [0, 1, 2496, 2500, 2504, 2600, 7496, 7500, 7504, 9496, 9500, 9504, 9600, 10000]

-- Names, for the JSON the conformance test reads.

def alleleName : Allele → String
  | Allele.effect => "effect"
  | Allele.other => "other"
  | Allele.third => "third"
  | Allele.noCall => "no_call"

def statusName : Status → String
  | Status.scored => "scored"
  | Status.unscorable => "unscorable"
  | Status.missing => "missing"

def methodName : PctMethod → String
  | PctMethod.curatedReference => "curated_reference"
  | PctMethod.alleleFrequency => "allele_frequency_estimate"
  | PctMethod.unavailable => "unavailable"

/-- The allele slots of a genotype, in order, or none when the rsID is absent.
The conformance test turns each slot into a concrete allele spelling and
concatenates them, which is exactly what `parse_vcf` does. -/
def genotypeSlots : Genotype → Option (List Allele)
  | Genotype.diploid a b => some [a, b]
  | Genotype.hemi a => some [a]
  | Genotype.triploid a b c => some [a, b, c]
  | Genotype.absent => none

def genotypeName : Genotype → String
  | Genotype.diploid a b => "diploid:" ++ alleleName a ++ "/" ++ alleleName b
  | Genotype.hemi a => "hemi:" ++ alleleName a
  | Genotype.triploid a b c =>
      "triploid:" ++ alleleName a ++ "/" ++ alleleName b ++ "/" ++ alleleName c
  | Genotype.absent => "absent"

end ClawBio.Prs
