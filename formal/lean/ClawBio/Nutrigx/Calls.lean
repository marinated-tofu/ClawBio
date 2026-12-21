import ClawBio.Nutrigx.Panel

/-!
# The SNP call, in Lean

A mirror of `extract_snp_genotypes` in
`skills/nutrigx/extract_genotypes.py`: given one panel SNP and the genotype
reported for it, decide a status and how many copies of the risk allele the
patient carries.

The Python works on genotype strings (`"CT"`), with `in`, `.count`, `set` and a
per-character complement map. The model works on a pair of `Base`s instead,
because Lean's String functions are defined by well-founded recursion and so do
not reduce in the kernel, which is what `Rules.lean` needs. The genotypes the
model covers are therefore exactly the two-base calls: a diploid call at a
single-nucleotide site, which is what every supported consumer export produces.
Longer calls (indels, VCF multi-allelic joins) are out of the model, and
`Findings.lean` records what the Python does with one.

`render` turns a decision back into the exact fields the Python returns;
nothing in `Rules.lean` depends on it.
-/

namespace ClawBio.Nutrigx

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

/-- A reported diploid call: two bases in the order they appear in the file,
or no call at all (an empty or one-character field, which `clean_genotype` and
`extract_snp_genotypes` turn into `no_call`). -/
inductive Genotype where
  | noCall
  | pair (first second : Base)
  deriving DecidableEq, Repr

def Genotype.flip : Genotype → Genotype
  | Genotype.noCall => Genotype.noCall
  | Genotype.pair x y => Genotype.pair x.comp y.comp

/-- `risk_allele in genotype`. -/
def Genotype.has (g : Genotype) (x : Base) : Bool :=
  match g with
  | Genotype.noCall => false
  | Genotype.pair p q => p == x || q == x

/-- `genotype.count(risk_allele)`. -/
def Genotype.count (g : Genotype) (x : Base) : Nat :=
  match g with
  | Genotype.noCall => 0
  | Genotype.pair p q => (if p == x then 1 else 0) + (if q == x then 1 else 0)

/-- `set(norm) <= {x}`: homozygous for `x`. -/
def Genotype.homFor (g : Genotype) (x : Base) : Bool :=
  match g with
  | Genotype.noCall => false
  | Genotype.pair p q => p == x && q == x

/-- `is_ambiguous`: both alleles of the SNP are complementary, so strand
cannot be inferred from the genotype. -/
def ambiguous (s : Snp) : Bool := s.refAllele == s.riskAllele.comp

/-- What `extract_snp_genotypes` decided for one SNP. The `normalised`
genotype is carried along because the report prints it. -/
inductive Call where
  /-- The rsID is absent from the input table. -/
  | notTested
  /-- The field is present but is not a diploid call. -/
  | noCall
  /-- A risk-allele count, with the genotype the count was read off. -/
  | found (copies : Nat) (normalised : Genotype)
  /-- The genotype contains an allele that is neither the reference nor the
      risk allele on either strand. -/
  | mismatch (reported : Genotype)
  deriving DecidableEq, Repr

/-- The body of `extract_snp_genotypes`'s per-SNP loop, for a genotype that is
present in the input table. -/
def callSnp (s : Snp) : Genotype → Call
  | Genotype.noCall => Call.noCall
  | g =>
    let direct := g.has s.riskAllele
    -- A palindromic SNP is never flipped: the flip would always "succeed" and
    -- turn homozygous reference into homozygous risk.
    let flipped := g.flip
    let viaFlip := !direct && !ambiguous s && flipped.has s.riskAllele
    if direct then
      Call.found (g.count s.riskAllele) g
    else if viaFlip then
      Call.found (flipped.count s.riskAllele) flipped
    else if g.homFor s.refAllele then
      Call.found 0 g
    else if g.homFor s.refAllele.comp then
      Call.found 0 flipped
    else
      Call.mismatch g

/-- Whether `compute_nutrient_risk_scores` will score this call: it requires
`status == "found"`. -/
def Call.scored : Call → Bool
  | Call.found _ _ => true
  | _ => false

def Call.copies : Call → Option Nat
  | Call.found k _ => some k
  | _ => none

/-! ## Writing a call out as Python does -/

def Genotype.render : Genotype → String
  | Genotype.noCall => ""
  | Genotype.pair x y => x.name ++ y.name

def Call.status : Call → String
  | Call.notTested => "not_tested"
  | Call.noCall => "no_call"
  | Call.found _ _ => "found"
  | Call.mismatch _ => "allele_mismatch"

/-- Every two-base call, plus the no-call, in a fixed order. -/
def allGenotypes : List Genotype :=
  Genotype.noCall ::
    ([Base.a, Base.c, Base.g, Base.t].flatMap fun x =>
      [Base.a, Base.c, Base.g, Base.t].map fun y => Genotype.pair x y)

/-- Every panel SNP against every genotype the model covers: the whole space
the call rules are proved over. -/
def allCallInputs : List (Snp × Genotype) :=
  panel.flatMap fun s => allGenotypes.map fun g => (s, g)

end ClawBio.Nutrigx
