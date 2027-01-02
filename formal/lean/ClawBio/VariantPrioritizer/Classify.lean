import ClawBio.VariantPrioritizer.Categories

/-!
# Resolving and classifying one variant, in Lean

A mirror of `call_zygosity` and `classify` in
`skills/clinical-variant-prioritizer/prioritize.py`.

The skill's own `data/clinical_panel.json` is gitignored and absent from the
checkout, so `api.run()` raises `FileNotFoundError` and `conftest.py` lists the
skill's suite in `BROKEN_TEST_DIRS`. Neither of the two functions modelled here
needs the panel: `call_zygosity` takes a genotype and a pair of alleles, and
`classify` takes one panel entry's annotations. The conformance test passes both
explicitly, so the subject of these proofs is the shipped code, not a
reconstruction of the missing file. What the panel blocks is the end-to-end run,
and `Rules.lean` says nothing about it.

## Why the annotations are modelled as flags

`classify` reads ClinVar significance only through four substring tests:

    is_pathogenic = "pathogenic" in sig and "conflicting" not in sig
    is_benign     = "benign"     in sig and "pathogenic"  not in sig
    is_uncertain  = ("uncertain" in sig) or ("conflicting" in sig)

so the category depends on the label through exactly which of `pathogenic`,
`benign`, `uncertain` and `conflicting` the lowercased string contains, and on
nothing else. `SigFlags` is those four bits, and the model enumerates all
sixteen. Strings themselves would not reduce in the kernel, and enumerating
sixteen flag combinations covers every label, including ones nobody has written
down yet.
-/

namespace ClawBio.VariantPrioritizer

/-! ## `call_zygosity` -/

/-- A reported diploid call, or no call at all — every field that is not
exactly two bases, which `call_zygosity` refuses. It used to truncate such a
field to its first two characters: `"CCT"` came back `ref`, dropping the `T`. -/
inductive Genotype where
  | noCall
  | pair (first second : Base)
  deriving DecidableEq, Repr

def Genotype.flip : Genotype → Genotype
  | Genotype.noCall => Genotype.noCall
  | Genotype.pair x y => Genotype.pair x.comp y.comp

def Genotype.count (g : Genotype) (x : Base) : Nat :=
  match g with
  | Genotype.noCall => 0
  | Genotype.pair p q => (if p == x then 1 else 0) + (if q == x then 1 else 0)

def Genotype.has (g : Genotype) (x : Base) : Bool :=
  match g with
  | Genotype.noCall => false
  | Genotype.pair p q => p == x || q == x

/-- `set(bases) <= {ref, alt}`. -/
def Genotype.within (g : Genotype) (r alt : Base) : Bool :=
  match g with
  | Genotype.noCall => false
  | Genotype.pair x y => (x == r || x == alt) && (y == r || y == alt)

inductive Zygosity where
  | ref
  | het
  | hom
  deriving DecidableEq, Repr

def zygosityOf : Nat → Zygosity
  | 0 => Zygosity.ref
  | 1 => Zygosity.het
  | _ => Zygosity.hom

/-- `call_zygosity`, after the fix.

`none` means the genotype resolves on neither strand — or is not a two-base call
at all — and `screen` then counts the locus `not_tested` rather than scoring it.
The strand is resolved by reading the whole call on one strand or the other,
never base by base, so a call mixing a plus-strand base with a minus-strand one
is refused rather than credited with an allele the site does not carry. -/
def callZygosity (r alt : Base) : Genotype → Option Zygosity
  | Genotype.noCall => none
  | g =>
    if g.within r alt then some (zygosityOf (g.count alt))
    else if g.flip.within r alt then some (zygosityOf (g.flip.count alt))
    else none

/-! ## `classify` -/

/-- Which of the four words the lowercased ClinVar significance contains. -/
structure SigFlags where
  pathogenic : Bool
  benign : Bool
  uncertain : Bool
  conflicting : Bool
  deriving DecidableEq, Repr

def SigFlags.isPathogenic (f : SigFlags) : Bool := f.pathogenic && !f.conflicting
def SigFlags.isBenign (f : SigFlags) : Bool := f.benign && !f.pathogenic
def SigFlags.isUncertain (f : SigFlags) : Bool := f.uncertain || f.conflicting

/-- `inheritance`, lowercased. `other` covers both a missing field and any value
the four comparisons do not match — `""` and `"xl"` reach the same branch, so the
model does not distinguish them. -/
inductive Inheritance where
  | ar
  | ad
  | riskFactor
  | dominant
  | other
  deriving DecidableEq, Repr

def Inheritance.isRecessive : Inheritance → Bool
  | Inheritance.ar => true
  | _ => false

def Inheritance.isDominantOrRisk : Inheritance → Bool
  | Inheritance.ad => true
  | Inheritance.riskFactor => true
  | Inheritance.dominant => true
  | _ => false

/-- `condition_severity in ("benign_trait", "low_penetrance")`. -/
inductive Severity where
  | benignSpectrum
  | other
  deriving DecidableEq, Repr

/-- One panel entry's annotations, as far as `classify` reads them. -/
structure Entry where
  sig : SigFlags
  inheritance : Inheritance
  severity : Severity
  deriving DecidableEq, Repr

/-- `classify`. The rationale string is not modelled; `Rules.lean` proves things
about the category, and the conformance test compares both. -/
def classify (e : Entry) : Zygosity → Category
  | Zygosity.ref => Category.reference
  | z =>
    if e.sig.isBenign then Category.benign
    else if e.sig.isUncertain then
      if e.inheritance.isRecessive && z == Zygosity.het
          && e.severity == Severity.benignSpectrum then
        Category.carrier
      else Category.uncertain
    else if e.sig.isPathogenic then
      if e.inheritance.isRecessive then
        if z == Zygosity.hom then Category.affected else Category.carrier
      else if e.inheritance.isDominantOrRisk then Category.actionable
      else
        -- A pathogenic allele in a gene whose inheritance model the panel does
        -- not give. The skill calls it actionable with a follow-up note, which
        -- over-calls a recessive carrier; see Rules.lean rule 12 and the
        -- ledger. Changing it is a clinical decision, not a code one.
        Category.actionable
    else Category.uncertain

/-! ## The input spaces -/

def allBases : List Base := [Base.a, Base.c, Base.g, Base.t]

def allGenotypes : List Genotype :=
  Genotype.noCall ::
    allBases.flatMap fun x => allBases.map fun y => Genotype.pair x y

/-- Every ordered allele pair the panel could declare, against every genotype the
model covers: 4 × 4 × 17 = 272. The degenerate pairs where ref = alt are kept
rather than excluded, because nothing in `call_zygosity` rejects them and
`Rules.lean` says what happens there. -/
def allZygosityInputs : List (Base × Base × Genotype) :=
  allBases.flatMap fun r =>
    allBases.flatMap fun alt => allGenotypes.map fun g => (r, alt, g)

def allSigFlags : List SigFlags :=
  [false, true].flatMap fun p =>
    [false, true].flatMap fun b =>
      [false, true].flatMap fun u =>
        [false, true].map fun c => ⟨p, b, u, c⟩

def allInheritance : List Inheritance :=
  [Inheritance.ar, Inheritance.ad, Inheritance.riskFactor, Inheritance.dominant,
   Inheritance.other]

def allSeverity : List Severity := [Severity.benignSpectrum, Severity.other]

def allZygosity : List Zygosity := [Zygosity.ref, Zygosity.het, Zygosity.hom]

/-- Every annotation combination `classify` can distinguish, against every
zygosity: 16 × 5 × 2 × 3 = 480. -/
def allClassifyInputs : List (Entry × Zygosity) :=
  allSigFlags.flatMap fun sig =>
    allInheritance.flatMap fun inh =>
      allSeverity.flatMap fun sev =>
        allZygosity.map fun z => (⟨sig, inh, sev⟩, z)

end ClawBio.VariantPrioritizer
