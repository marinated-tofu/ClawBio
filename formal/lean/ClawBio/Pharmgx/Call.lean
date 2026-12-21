import ClawBio.Pharmgx.Genes

/-!
# The genotype call, in Lean

A mirror of `call_diplotype` and `call_phenotype` in
`skills/pharmgx-reporter/pharmgx_reporter.py`, for the star-allele and DPYD
genes.

The input is one alt-allele count per variant, in the gene's table order:
`none` means the SNP is not on the chip, `some k` means k alt alleles.

The call produces a structured `Diplotype`, and `render` turns that into the
exact string the Python returns. Python does the same work with string surgery
(`"/".join`, `split("/")`, `.upper()`, a regex for the coverage note); doing it
on structure instead is what lets Lean's kernel evaluate the rules in
`Rules.lean`, because Lean's string functions are defined by well-founded
recursion and do not reduce definitionally. The split is not a liberty taken
with the algorithm: `tests/formal/test_pharmgx_conformance.py` feeds every
input here to the real Python and requires `render` to match it byte for byte,
so the structure and the strings are pinned to the shipped behaviour together.
-/

namespace ClawBio.Pharmgx

/-- The alt-allele count at one variant: `none` when the SNP is not genotyped. -/
abbrev Calls := List (Option Nat)

/-- A variant that was detected, with how many copies. Mirrors the `detected`
list in `call_diplotype`. -/
structure Hit where
  rsid : String
  allele : String
  copies : Nat
  effect : Effect
  deriving Repr, DecidableEq

/-- What `call_diplotype` decided, before it is written out as a string. -/
inductive Diplotype where
  /-- No SNP of this gene was on the chip. -/
  | notTested
  /-- Two or more heterozygous variants with at least one no-function allele:
      unphased data cannot say which copy carries what. -/
  | phaseAmbiguity (hets : List Hit)
  /-- Two allele names, with the `(n/m SNPs tested)` note when the Python
      appends one. -/
  | alleles (a1 a2 : String) (coverage : Option (Nat × Nat))
  deriving Repr, DecidableEq

/-- Python's `sorted(..., key=lambda v: v["effect"] != "no_function")`, which is
a stable partition rather than a full sort. -/
def noFunctionFirst (hits : List Hit) : List Hit :=
  hits.filter (fun h => h.effect == Effect.noFunction) ++
    hits.filter (fun h => h.effect != Effect.noFunction)

def tested (calls : Calls) : Nat := (calls.filter Option.isSome).length

def detected (g : Gene) (calls : Calls) : List Hit :=
  (g.variants.zip calls).filterMap fun (v, c) =>
    match c with
    | some k => if k > 0 then some ⟨v.rsid, v.allele, k, v.effect⟩ else none
    | none => none

/-- Each detected copy as its own allele, so a homozygous hit counts twice.
Mirrors the `for _ in range(v["copies"])` comprehension. -/
def copiesOf (hits : List Hit) : List (String × Effect) :=
  hits.flatMap fun h => List.replicate h.copies (h.allele, h.effect)

def dpydDiplotype (g : Gene) (calls : Calls) : Diplotype :=
  let hits := detected g calls
  let n := g.variants.length
  let t := tested calls
  let note := if t < n then some (t, n) else none
  if hits.isEmpty then
    Diplotype.alleles "Normal" "Normal" note
  else
    -- CPIC: two different decreased or no-function variants are presumed to be
    -- on different gene copies. With more than two, keep the two
    -- lowest-function ones, no-function first.
    let ranked := (noFunctionFirst hits |> copiesOf).take 2
    match ranked with
    | [(a, _)] => Diplotype.alleles "Normal" a note
    | [(a, ea), (b, _)] =>
      -- An untested SNP can no longer change the call once two alleles are
      -- ranked and the first is a no-function one.
      let settled := ea == Effect.noFunction
      Diplotype.alleles a b (if settled then none else note)
    | _ => Diplotype.alleles "Normal" "Normal" note

def starDiplotype (g : Gene) (calls : Calls) : Diplotype :=
  let hits := detected g calls
  if hits.isEmpty then
    let n := g.variants.length
    let t := tested calls
    Diplotype.alleles g.ref g.ref (if t < n then some (t, n) else none)
  else
    let sorted := noFunctionFirst hits
    let het := sorted.filter (fun h => h.copies == 1)
    if het.length ≥ 2 && het.any (fun h => h.effect == Effect.noFunction) then
      Diplotype.phaseAmbiguity het
    else
      -- Fill two allele slots in table order; a homozygous hit fills both.
      -- Note what this does not do: a third detected allele has nowhere to go
      -- and is dropped. See Findings.lean.
      let fill := sorted.foldl
        (fun (slots : List String × List String) h =>
          if h.copies == 2 then (slots.1 ++ [h.allele], slots.2 ++ [h.allele])
          else if h.copies == 1 then
            if slots.1.isEmpty then (slots.1 ++ [h.allele], slots.2)
            else if slots.2.isEmpty then (slots.1, slots.2 ++ [h.allele])
            else slots
          else slots)
        ([], [])
      let a1 := fill.1.head?.getD g.ref
      let a2 := fill.2.head?.getD g.ref
      -- Python sorts the pair; the star-allele branch adds no coverage note.
      if a1 ≤ a2 then Diplotype.alleles a1 a2 none else Diplotype.alleles a2 a1 none

def callDiplotype (g : Gene) (calls : Calls) : Diplotype :=
  if tested calls == 0 then Diplotype.notTested
  else match g.kind with
    | Kind.dpyd => dpydDiplotype g calls
    | Kind.star => starDiplotype g calls

/-- What `call_phenotype` decided. -/
inductive Phenotype where
  | notGenotyped
  | phaseAmbiguity (hets : List Hit)
  | incompleteCoverage (tested total : Nat)
  /-- A description from the gene's own phenotype table. -/
  | called (description : String)
  /-- The diplotype is not in the gene's table: Python's
      `Unknown (unmapped diplotype: ...)`. -/
  | unmapped
  deriving Repr, DecidableEq

def lookupPhenotype (g : Gene) (a1 a2 : String) : Phenotype :=
  match g.phenotypes.find? (fun (_, pairs) =>
      pairs.any fun (x, y) => (a1 == x && a2 == y) || (a1 == y && a2 == x)) with
  | some (desc, _) => Phenotype.called desc
  | none => Phenotype.unmapped

def callPhenotype (g : Gene) : Diplotype → Phenotype
  | Diplotype.notTested => Phenotype.notGenotyped
  | Diplotype.phaseAmbiguity hets => Phenotype.phaseAmbiguity hets
  | Diplotype.alleles a1 a2 coverage =>
    match coverage with
    | some (t, n) => if t < n then Phenotype.incompleteCoverage t n else lookupPhenotype g a1 a2
    | none => lookupPhenotype g a1 a2

structure Result where
  diplotype : Diplotype
  phenotype : Phenotype
  deriving Repr, DecidableEq

def call (g : Gene) (calls : Calls) : Result :=
  let d := callDiplotype g calls
  ⟨d, callPhenotype g d⟩

/-! ## Writing the call out as Python does

Only `Tables.lean` uses these, to produce the JSON the conformance test
replays. Nothing in `Rules.lean` depends on them. -/

def renderHets (hets : List Hit) : String :=
  String.intercalate " + " (hets.map fun h => s!"{h.allele}({h.rsid})")

def renderDiplotype : Diplotype → String
  | Diplotype.notTested => "NOT_TESTED"
  | Diplotype.phaseAmbiguity hets => s!"Indeterminate (phase ambiguity: {renderHets hets})"
  | Diplotype.alleles a1 a2 coverage =>
    let base := s!"{a1}/{a2}"
    match coverage with
    | some (t, n) => s!"{base} ({t}/{n} SNPs tested)"
    | none => base

def renderPhenotype (d : Diplotype) : Phenotype → String
  | Phenotype.notGenotyped => "Indeterminate (not genotyped)"
  | Phenotype.phaseAmbiguity hets => s!"Indeterminate (phase ambiguity: {renderHets hets})"
  | Phenotype.incompleteCoverage t n => s!"Indeterminate (incomplete coverage: {t}/{n} SNPs tested)"
  | Phenotype.called desc => desc
  | Phenotype.unmapped => s!"Unknown (unmapped diplotype: {renderDiplotype d})"

/-- Every alt-allele count vector for a gene: `none`, 0, 1 or 2 per variant. -/
def inputsFor (g : Gene) : List Calls :=
  g.variants.foldl
    (fun acc _ => acc.flatMap fun pre =>
      [none, some 0, some 1, some 2].map fun c => pre ++ [c])
    [[]]

/-- Every gene paired with every one of its inputs: the whole space the rules
in `Rules.lean` are proved over. -/
def allInputs : List (Gene × Calls) :=
  genes.flatMap fun g => (inputsFor g).map fun calls => (g, calls)

end ClawBio.Pharmgx
