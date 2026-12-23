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
  /-- Two allele names; `dropped` is how many further variant copies the two
      slots could not hold, and `coverage` carries the `(n/m SNPs tested)`
      note when the Python appends one. -/
  | alleles (a1 a2 : String) (dropped : Nat) (coverage : Option (Nat × Nat))
  deriving Repr, DecidableEq

/-- `_EFFECT_RANK` in pharmgx_reporter: the order the two allele slots are
filled in. Lower is less function, and less function wins a slot. -/
def effectRank : Effect → Nat
  | Effect.noFunction => 0
  | Effect.decreasedFunction => 1
  | Effect.normalFunction => 2
  | Effect.increasedFunction => 3

/-- Python's `sorted(padded, key=rank)`, which is stable. A four-way partition
is the same function on a four-valued key, and unlike `List.mergeSort` it
reduces in the kernel, so the rules in `Rules.lean` can be `decide`d. -/
def byFunction (copies : List (String × Effect)) : List (String × Effect) :=
  let tier (r : Nat) := copies.filter (fun c => effectRank c.2 == r)
  tier 0 ++ tier 1 ++ tier 2 ++ tier 3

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

/-- `_pair_from_counts`: every detected copy competes for two slots, ranked by
function, with reference alleles filling what is left. Returns the pair in the
order the report prints it, and how many copies had nowhere to go. -/
def pairFromCounts (g : Gene) (calls : Calls) : String × String × Nat :=
  let copies := copiesOf (detected g calls)
  let padded := copies ++ List.replicate (2 - copies.length) (g.ref, Effect.normalFunction)
  let ranked := (byFunction padded).take 2
  let dropped := copies.length - 2
  let a1 := (ranked[0]?).map Prod.fst |>.getD g.ref
  let a2 := (ranked[1]?).map Prod.fst |>.getD g.ref
  if a2 == g.ref && a1 != g.ref then (a2, a1, dropped)
  else if a1 != g.ref && a2 != g.ref && g.kind != Kind.dpyd then
    -- Star-allele genes print the pair alphabetically ("*1/*2"); DPYD keeps the
    -- ranked order its table is written in ("*2A/*13").
    if a1 ≤ a2 then (a1, a2, dropped) else (a2, a1, dropped)
  else (a1, a2, dropped)

/-- `_core_diplotype`: the call for a fully specified set of counts, with no
coverage note. -/
def coreDiplotype (g : Gene) (calls : Calls) : Diplotype :=
  let hits := detected g calls
  if hits.isEmpty then Diplotype.alleles g.ref g.ref 0 none
  else
    let noFunctionCopies :=
      (hits.filter (fun h => h.effect == Effect.noFunction)).foldl (fun n h => n + h.copies) 0
    let het := hits.filter (fun h => h.copies == 1)
    -- Phase ambiguity: two or more heterozygous variants with at least one
    -- no-function allele cannot be assigned to copies from unphased data.
    -- Two no-function copies are the exception: the patient then has no
    -- functional copy however the alleles are arranged, so the lowest tier is
    -- certain and the flag would withhold an answer that is not in doubt.
    if g.kind != Kind.dpyd && noFunctionCopies < 2 && het.length ≥ 2 &&
        het.any (fun h => h.effect == Effect.noFunction) then
      Diplotype.phaseAmbiguity het
    else
      let (a1, a2, dropped) := pairFromCounts g calls
      Diplotype.alleles a1 a2 dropped none

/-- Every way the ungenotyped SNPs could have come out: 0, 1 or 2 copies each.
Mirrors `itertools.product((0, 1, 2), repeat=len(untested))`. -/
def completions (calls : Calls) : List Calls :=
  calls.foldl
    (fun acc c => acc.flatMap fun pre =>
      match c with
      | some k => [pre ++ [some k]]
      | none => ([0, 1, 2] : List Nat).map fun k => pre ++ [some k])
    [[]]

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

/-- `_lookup_phenotype`, for a diplotype that carries no coverage note. The
dropped-allele count is not part of the lookup: Python splits the string on
`"("` before matching, so `*10/*10 (+4 more variant alleles)` looks up
`*10/*10`. -/
def corePhenotype (g : Gene) : Diplotype → Phenotype
  | Diplotype.notTested => Phenotype.notGenotyped
  | Diplotype.phaseAmbiguity hets => Phenotype.phaseAmbiguity hets
  | Diplotype.alleles a1 a2 _ _ => lookupPhenotype g a1 a2

/-- `_coverage_is_settled`: true when no genotype of the ungenotyped SNPs could
change the phenotype. -/
def coverageSettled (g : Gene) (calls : Calls) : Bool :=
  match (completions calls).map (fun c => corePhenotype g (coreDiplotype g c)) with
  | [] => true
  | p :: ps => ps.all (fun q => q == p)

def callDiplotype (g : Gene) (calls : Calls) : Diplotype :=
  if tested calls == 0 then Diplotype.notTested
  else
    match coreDiplotype g calls with
    | Diplotype.alleles a1 a2 dropped _ =>
      if calls.any Option.isNone && !coverageSettled g calls then
        Diplotype.alleles a1 a2 dropped (some (tested calls, g.variants.length))
      else Diplotype.alleles a1 a2 dropped none
    | d => d

def callPhenotype (g : Gene) : Diplotype → Phenotype
  | Diplotype.notTested => Phenotype.notGenotyped
  | Diplotype.phaseAmbiguity hets => Phenotype.phaseAmbiguity hets
  | Diplotype.alleles a1 a2 dropped coverage =>
    match coverage with
    | some (t, n) => if t < n then Phenotype.incompleteCoverage t n
                     else lookupPhenotype g a1 a2
    | none => corePhenotype g (Diplotype.alleles a1 a2 dropped none)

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
  | Diplotype.alleles a1 a2 dropped coverage =>
    let named := s!"{a1}/{a2}"
    let base :=
      if dropped == 0 then named
      else if dropped == 1 then s!"{named} (+1 more variant allele)"
      else s!"{named} (+{dropped} more variant alleles)"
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
