import ClawBio.Prs.Generated

/-!
# The gwas-prs scoring core, in Lean

A mirror of the arithmetic in `skills/gwas-prs/gwas_prs.py`: how a genotype
becomes an allele dosage (`compute_allele_dosage`), how dosages and weights
become a raw polygenic score (`calculate_prs`), and how a percentile becomes a
risk band (`_assign_risk_category` over `RISK_CATEGORIES`).

## What is in and what is out

Modelled: `compute_allele_dosage`, the `sum(weight * dosage)` of
`calculate_prs` together with its scored/missing bookkeeping, and
`_assign_risk_category`.

Not modelled: `parse_scoring_file`, `load_genotypes` and the rest of the I/O,
`_percentile_from_z` (an `erf`, which has no exact integer counterpart), and
the two percentile tiers of `estimate_percentile` that stand on it. The
genotype *spellings* are deliberately not modelled as strings either: Lean's
`String` functions are well-founded recursive and do not reduce in the kernel,
so a `decide` over them would not close. Instead a genotype is an inductive
pair of abstract alleles, and
`tests/formal/test_prs_conformance.py` maps each one onto the concrete string
the real parser would produce (`effect → 'A'`, `other → 'G'`, `third → 'C'`,
`noCall → '-'`) and checks the real Python agrees on every one.

## Units

Weights and scores are `Int` in micro-units, 1e-6 of a log-odds unit, exported
from the Python by `formal/scripts/export_prs.py`. Percentiles are `Int` in
tenths of a percent, the precision `estimate_percentile` reports. Floats are
kept out on purpose: float addition is not associative, so the
order-independence theorem in `Rules.lean` would be false if stated over
`Float`, and stating it over `Int` and separately bounding the float error in
the conformance test says what is actually true.
-/

namespace ClawBio.Prs

/-- An allele as the scoring file labels it, not as a base. `third` is any
base that is neither the effect nor the other allele: a tri-allelic site, or a
genotype reported on the opposite strand. `noCall` is a non-base character in
the genotype slot (`-`, `0`, or 23andMe's `I`/`D` indel spellings).

`compute_allele_dosage` compares characters, so it has no notion of these
categories; the point of naming them is that the rules can. -/
inductive Allele where
  | effect
  | other
  | third
  | noCall
  deriving DecidableEq, Repr

/-- A genotype as it reaches `compute_allele_dosage`. `absent` is the rsID not
appearing in the genotype file at all, which `calculate_prs` handles on the
other branch. `hemi` is the single-character hemizygous case the docstring
calls out. -/
inductive Genotype where
  | diploid (a b : Allele)
  | hemi (a : Allele)
  | absent
  deriving DecidableEq, Repr

/-- `compute_allele_dosage` counts characters equal to the effect allele. -/
def alleleDosage : Allele → Int
  | Allele.effect => 1
  | _ => 0

/-- `compute_allele_dosage(genotype, effect_allele)`. An `absent` rsID never
reaches it; `calculate_prs` records a contribution of 0 with
`"dosage": None`, which this model spells as dosage 0 with `scored = false`. -/
def dosage : Genotype → Int
  | Genotype.diploid a b => alleleDosage a + alleleDosage b
  | Genotype.hemi a => alleleDosage a
  | Genotype.absent => 0

/-- Whether `calculate_prs` puts the variant in `variants_used` and marks it
`"status": "scored"`. Everything present in the genotype dict is scored; the
code looks no further than `rsid in genotype_dict`. -/
def scored : Genotype → Bool
  | Genotype.absent => false
  | _ => true

/-- Swap which of the two declared alleles is the effect allele. In the
Python this is calling `compute_allele_dosage` with `other_allele` in place of
`effect_allele`; the genotype string is untouched, which is why `third` and
`noCall` are untouched here. -/
def flipAllele : Allele → Allele
  | Allele.effect => Allele.other
  | Allele.other => Allele.effect
  | a => a

def flip : Genotype → Genotype
  | Genotype.diploid a b => Genotype.diploid (flipAllele a) (flipAllele b)
  | Genotype.hemi a => Genotype.hemi (flipAllele a)
  | Genotype.absent => Genotype.absent

/-- The genotype is a well-formed diploid call in the variant's own two
alleles: exactly the case in which "dosage" and "2 - dosage" are both
meaningful. -/
def biallelicDiploid : Genotype → Bool
  | Genotype.diploid a b =>
      (a == Allele.effect || a == Allele.other) &&
      (b == Allele.effect || b == Allele.other)
  | _ => false

/-- Every allele actually present is one the variant declares. A genotype that
fails this is being scored against alleles it does not contain. -/
def allelesConsistent : Genotype → Bool
  | Genotype.diploid a b =>
      (a != Allele.third && a != Allele.noCall) &&
      (b != Allele.third && b != Allele.noCall)
  | Genotype.hemi a => a != Allele.third && a != Allele.noCall
  | Genotype.absent => true

/-- A variant as `calculate_prs` sees it: one weight, one genotype. -/
structure Variant where
  weight : Int
  genotype : Genotype
  deriving DecidableEq, Repr

/-- One row's contribution to the raw score, in micro-units. -/
def contribution (v : Variant) : Int := v.weight * dosage v.genotype

/-- `raw_score = sum(weight * dosage)`, in micro-units. -/
def score (vs : List Variant) : Int := (vs.map contribution).sum

def variantsUsed (vs : List Variant) : Nat := (vs.filter (fun v => scored v.genotype)).length

def variantsMissing (vs : List Variant) : Nat :=
  (vs.filter (fun v => !scored v.genotype)).length

-- ## Risk bands

inductive Band where
  | low
  | average
  | elevated
  | high
  deriving DecidableEq, Repr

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

-- ## The input space
--
-- Three spaces, because the three functions take unrelated inputs. Each is
-- replayed through the real Python by tests/formal/test_prs_conformance.py.

def allAlleles : List Allele :=
  [Allele.effect, Allele.other, Allele.third, Allele.noCall]

/-- Every genotype the model can express: 4 x 4 diploid, 4 hemizygous, and the
rsID being absent. -/
def allGenotypes : List Genotype :=
  (allAlleles.flatMap fun a => allAlleles.map fun b => Genotype.diploid a b)
    ++ allAlleles.map Genotype.hemi
    ++ [Genotype.absent]

/-- Zero, one micro-unit (the smallest representable weight), a negative
weight, and the real weights of the bundled demo panel. -/
def weights : List Int := [0, 1, -250000] ++ demoWeights

def allVariants : List Variant :=
  weights.flatMap fun w => allGenotypes.map fun g => { weight := w, genotype := g }

/-- A small pool for the enumerated score rules: one variant of each kind that
matters (a reference homozygote, a heterozygote, an effect homozygote, a
no-call, a tri-allelic call and an absent rsID), with the demo panel's largest
weight and a negative one. -/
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

/-- Each risk-band cutoff, either side of it, and the ends of the range. -/
def allPercentiles : List Int :=
  [0, 1, 249, 250, 251, 749, 750, 751, 949, 950, 951, 1000]

-- Names, for the JSON the conformance test reads.

def alleleName : Allele → String
  | Allele.effect => "effect"
  | Allele.other => "other"
  | Allele.third => "third"
  | Allele.noCall => "no_call"

/-- The concrete characters the conformance test spells a genotype with. -/
def alleleChar : Allele → String
  | Allele.effect => "A"
  | Allele.other => "G"
  | Allele.third => "C"
  | Allele.noCall => "-"

/-- The genotype string `compute_allele_dosage` would receive, or `absent`. -/
def genotypeSpelling : Genotype → Option String
  | Genotype.diploid a b => some (alleleChar a ++ alleleChar b)
  | Genotype.hemi a => some (alleleChar a)
  | Genotype.absent => none

def genotypeName : Genotype → String
  | Genotype.diploid a b => "diploid:" ++ alleleName a ++ "/" ++ alleleName b
  | Genotype.hemi a => "hemi:" ++ alleleName a
  | Genotype.absent => "absent"

end ClawBio.Prs
