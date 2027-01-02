import ClawBio.Methylation.Panel

/-!
# Resolving a genotype, in Lean

A mirror of `count_risk_alleles` and the per-SNP loop of `analyse` in
`skills/claw-methylation-cycle/methylation_cycle.py`: given one panel SNP and
the genotype reported for it, decide how many copies of the risk allele the
patient carries, or that the genotype cannot be resolved at all.

The Python works on genotype strings (`"CT"`), with `len`, `set`, `.count` and
a per-base complement map. The model works on a pair of `Base`s instead, because
Lean's String functions are defined by well-founded recursion and so do not
reduce in the kernel, which is what `Rules.lean` needs. `Genotype.noCall` stands
for every field that is not exactly two bases — empty, a single allele from a
half call, or a longer string from an indel or a non-diploid `1/1/1` join —
because `count_risk_alleles` now refuses all of them the same way.

`render` turns a decision back into the exact fields the Python returns; nothing
in `Rules.lean` depends on it.
-/

namespace ClawBio.Methylation

/-- `COMPLEMENT`. -/
def Base.comp : Base → Base
  | Base.a => Base.t
  | Base.t => Base.a
  | Base.c => Base.g
  | Base.g => Base.c

def Base.name : Base → String
  | Base.a => "A"
  | Base.c => "C"
  | Base.g => "G"
  | Base.t => "T"

/-- A reported diploid call: two bases in the order they appear in the file, or
no call at all — every field that is not exactly two bases, which
`count_risk_alleles` refuses. -/
inductive Genotype where
  | noCall
  | pair (first second : Base)
  deriving DecidableEq, Repr

def Genotype.flip : Genotype → Genotype
  | Genotype.noCall => Genotype.noCall
  | Genotype.pair x y => Genotype.pair x.comp y.comp

/-- `genotype.count(allele)`. -/
def Genotype.count (g : Genotype) (x : Base) : Nat :=
  match g with
  | Genotype.noCall => 0
  | Genotype.pair p q => (if p == x then 1 else 0) + (if q == x then 1 else 0)

/-- `allele in genotype`. -/
def Genotype.has (g : Genotype) (x : Base) : Bool :=
  match g with
  | Genotype.noCall => false
  | Genotype.pair p q => p == x || q == x

/-- `set(genotype) <= {p, q}`: every base of the call is one of the two. -/
def Genotype.within (g : Genotype) (p q : Base) : Bool :=
  match g with
  | Genotype.noCall => false
  | Genotype.pair x y => (x == p || x == q) && (y == p || y == q)

/-- `set(genotype) <= plus`: every base of the call is one the site carries on
the plus strand, for a SNP whose allele pair the panel declares. -/
def onPlusStrand (s : Snp) (g : Genotype) : Bool :=
  match s.plusPair with
  | none => false
  | some (plusRef, plusRisk) => g.within plusRef plusRisk

/-- `set(genotype) <= coding`: the same on the complement strand, which is the
coding strand the panel states `risk_allele` on. -/
def onCodingStrand (s : Snp) (g : Genotype) : Bool :=
  match s.plusPair with
  | none => false
  | some (plusRef, plusRisk) => g.within plusRef.comp plusRisk.comp

/-- Whether the panel declares this site's allele pair at all. Five of the nine
SNPs do not, and for those nothing in the repository says which two alleles the
site carries, so no genotype can be checked against it. -/
def hasAllelePair (s : Snp) : Bool := s.plusPair.isSome

/-- `count_risk_alleles`, after the fix.

`none` means the genotype could not be resolved: it is not exactly two bases, or
the site's allele pair is known and the call belongs to neither reading of it.
`analyse` then excludes the SNP from the panel coverage and from the capacity,
rather than reporting it as wildtype.

For a SNP with no declared pair the count is still read off the reported bases,
because there is nothing to check it against. That is not a modelling shortcut;
it is what the code does, and `Rules.lean` states it as such. -/
def countRisk (s : Snp) : Genotype → Option Nat
  | Genotype.noCall => none
  | g =>
    match s.plusPair with
    | some (_, plusRisk) =>
      if onPlusStrand s g then some (g.count plusRisk)
      else if onCodingStrand s g then some (g.count s.riskAllele)
      else none
    | none => some (g.count s.riskAllele)

/-- `estimate_activity`. -/
def activity (s : Snp) (k : Nat) : Nat :=
  if k == 0 then 100 else if k == 1 then s.activityHet else s.activityHom

/-- What `analyse` decided for one SNP: `none` when nothing usable was measured,
whether because the rsID was absent, the field was a half call, or the genotype
resolved on neither strand. -/
abbrev Assessment := List (Option Nat)

/-- The per-SNP status string `analyse` writes into `gene_results`. -/
inductive Status where
  | notAssessed
  | noCall
  | alleleMismatch
  | normal
  | heterozygous
  | homozygousRisk
  deriving DecidableEq, Repr

/-- The status for a genotype present in the input file. -/
def statusOf (s : Snp) (g : Genotype) : Status :=
  match countRisk s g with
  | none => match g with
            | Genotype.noCall => Status.noCall
            | _ => Status.alleleMismatch
  | some 0 => Status.normal
  | some 1 => Status.heterozygous
  | some _ => Status.homozygousRisk

/-- Whether the SNP enters the capacity arithmetic: `activity_pct is not None`. -/
def scored (s : Snp) (g : Genotype) : Bool := (countRisk s g).isSome

/-! ## Writing a call out as Python does -/

def Genotype.render : Genotype → String
  | Genotype.noCall => ""
  | Genotype.pair x y => x.name ++ y.name

def Status.name : Status → String
  | Status.notAssessed => "not_assessed"
  | Status.noCall => "no_call"
  | Status.alleleMismatch => "allele_mismatch"
  | Status.normal => "normal"
  | Status.heterozygous => "heterozygous"
  | Status.homozygousRisk => "homozygous_risk"

/-- Every two-base call, plus the no-call, in a fixed order. -/
def allGenotypes : List Genotype :=
  Genotype.noCall ::
    ([Base.a, Base.c, Base.g, Base.t].flatMap fun x =>
      [Base.a, Base.c, Base.g, Base.t].map fun y => Genotype.pair x y)

/-- Every panel SNP against every genotype the model covers: the whole space the
call rules are proved over. -/
def allCallInputs : List (Snp × Genotype) :=
  panel.flatMap fun s => allGenotypes.map fun g => (s, g)

end ClawBio.Methylation
