import ClawBio.Methylation.Calls

/-!
# The methylation capacity, in Lean

A mirror of `analyse`'s decision layer in
`skills/claw-methylation-cycle/methylation_cycle.py`: the MTHFR combined
activity, the BH4 axis capacity, the dopamine and serotonin bands, and the Net
Methylation Capacity with its panel coverage.

The input is one risk-allele count per panel SNP, in panel order: `none` means
the SNP contributed nothing — the rsID was absent, the field was a half call, or
the genotype resolved on neither strand of the site — and `some k` means a
resolved call of k copies.

**All arithmetic is on `Nat` in fixed units.** Weights are whole hundredths and
activities whole percentages, so the exact Net Methylation Capacity is the
rational `num / den` with

* `num = Σ contributionᵢ * weightᵢ` over the SNPs that were scored;
* `den = Σ weightᵢ` over the same SNPs.

The skill accumulates that sum as a `Fraction` over the same hundredths and
rounds it with `round`, which rounds halves to even, so `roundHalfEven num den`
is the same computation and not an approximation of it. It used to accumulate in
binary floating point, which made the last published digit depend on the order
of the rows in `PANEL`: the five contributions of `Rules.lean`'s
`exactHalvesRoundToEven` came to 92.49999999999998 or 92.50000000000001
depending on that order, and published 93 on 48 of the 120 orderings.

## Withholding rather than guessing

The MTHFR combined activity depends on *both* MTHFR SNPs, and the BH4 capacity
on those two and on MTRR. An unassessed SNP therefore stands for every count it
could have had, and a figure is published only when all of them agree. That is
not blanket caution: `resolvedBand` still names a band whenever every candidate
value falls in the same one, which is how a compound heterozygote with MTRR
untyped keeps its `Severely Reduced` bands.
-/

namespace ClawBio.Methylation

/-! ## Rounding -/

/-- `round(Fraction(num, den))`: nearest integer, halves to even, which is what
Python's `round` does. -/
def roundHalfEven (num den : Nat) : Nat :=
  if 2 * (num % den) < den then num / den
  else if den < 2 * (num % den) then num / den + 1
  else if (num / den) % 2 == 0 then num / den
  else num / den + 1

/-! ## Agreement across the counts an unassessed SNP could have had -/

/-- `_candidate_counts`: the measured count, or all three. -/
def candidateCounts : Option Nat → List Nat
  | some k => [k]
  | none => [0, 1, 2]

/-- `_resolved`, on a list that may repeat: the single value every entry agrees
on, or `none`. The Python de-duplicates into a set first; agreeing on one value
is the same condition. -/
def resolved {α : Type} [BEq α] : List α → Option α
  | [] => none
  | x :: rest => if rest.all (· == x) then some x else none

def loOf : List Nat → Nat
  | [] => 0
  | x :: rest => rest.foldl min x

def hiOf : List Nat → Nat
  | [] => 0
  | x :: rest => rest.foldl max x

/-! ## MTHFR -/

/-- `compute_mthfr_combined`. -/
def mthfrCombined (n677 n1298 : Nat) : Nat :=
  if n677 ≥ 1 && n1298 ≥ 1 then
    if n677 == 1 && n1298 == 1 then 15
    else if n677 == 2 then 12
    else if n1298 == 2 then 20
    else 15
  else if n677 == 2 then 30
  else if n677 == 1 then 65
  else if n1298 == 2 then 60
  else if n1298 == 1 then 80
  else 100

/-- The 9 positions of the panel, by name, so nothing here compares Strings. -/
def idx677 : Nat := 0
def idx1298 : Nat := 1
def idxMtrr : Nat := 2

def countAt (asm : Assessment) (i : Nat) : Option Nat := (asm[i]?).join

/-- Every combined activity the measured MTHFR SNPs leave open. -/
def mthfrCandidates (asm : Assessment) : List Nat :=
  (candidateCounts (countAt asm idx677)).flatMap fun a =>
    (candidateCounts (countAt asm idx1298)).map fun b => mthfrCombined a b

/-- Every compound-heterozygosity verdict they leave open. -/
def compoundHetCandidates (asm : Assessment) : List Bool :=
  (candidateCounts (countAt asm idx677)).flatMap fun a =>
    (candidateCounts (countAt asm idx1298)).map fun b => a ≥ 1 && b ≥ 1

/-! ## BH4 -/

/-- `MTRR_MODIFIER`, in hundredths. -/
def mtrrModifier : Nat → Nat
  | 0 => 100
  | 1 => 88
  | _ => 75

/-- Every BH4 capacity the measured MTHFR and MTRR SNPs leave open. -/
def bh4Candidates (asm : Assessment) : List Nat :=
  (mthfrCandidates asm).flatMap fun act =>
    (candidateCounts (countAt asm idxMtrr)).map fun k =>
      roundHalfEven (act * mtrrModifier k) 100

/-! ## The bands -/

inductive Impact where
  | severelyReduced
  | moderatelyReduced
  | withinNormalRange
  deriving DecidableEq, Repr

/-- `_dopamine_impact`. -/
def dopamineImpact (bh4 : Nat) : Impact :=
  if bh4 < 35 then Impact.severelyReduced
  else if bh4 < 60 then Impact.moderatelyReduced
  else Impact.withinNormalRange

/-- `_serotonin_impact`. TPH2's higher Km makes serotonin the more sensitive of
the two, which is the 45/70 against dopamine's 35/60. -/
def serotoninImpact (bh4 : Nat) : Impact :=
  if bh4 < 45 then Impact.severelyReduced
  else if bh4 < 70 then Impact.moderatelyReduced
  else Impact.withinNormalRange

inductive Bh4Status where
  | critical
  | low
  | normal
  deriving DecidableEq, Repr

/-- `_bh4_status`. -/
def bh4Status (bh4 : Nat) : Bh4Status :=
  if bh4 < 40 then Bh4Status.critical
  else if bh4 < 65 then Bh4Status.low
  else Bh4Status.normal

inductive NmcStatus where
  | unknown
  | critical
  | low
  | borderline
  | normal
  deriving DecidableEq, Repr

/-- `_nmc_status`. -/
def nmcStatus : Option Nat → NmcStatus
  | none => NmcStatus.unknown
  | some nmc =>
    if nmc < 40 then NmcStatus.critical
    else if nmc < 60 then NmcStatus.low
    else if nmc < 80 then NmcStatus.borderline
    else NmcStatus.normal

/-- `_resolved_band`: the band every candidate falls in, or `none` for the
`INDETERMINATE` string the report prints. -/
def resolvedBand {β : Type} [BEq β] (candidates : List Nat) (band : Nat → β) :
    Option β :=
  resolved (candidates.map band)

/-! ## The Net Methylation Capacity -/

/-- One SNP's contribution, as a whole percentage.

For CBS the risk allele *raises* activity to 120 or 140, and the raised activity
is what costs methylation capacity, so the contribution is `max(0, 200 - act)`.
`Nat` subtraction truncates at zero, which is that `max`. -/
def contribution (s : Snp) (k : Nat) : Nat :=
  if s.inverse then 200 - activity s k else activity s k

/-- `nmc_numerator`, in percent × hundredths. rs1801133 is excluded from the
loop and handled by `mthfrNumerator`; a zero-weight SNP contributes nothing. -/
def loopNumerator (asm : Assessment) : Nat :=
  (((panel.zipIdx).zip asm).filterMap fun ((s, i), c) =>
    if i == idx677 || s.weight == 0 then none
    else c.map fun k => contribution s k * s.weight).sum

/-- `nmc_weight_assessed`, over the same SNPs. -/
def loopDenominator (asm : Assessment) : Nat :=
  (((panel.zipIdx).zip asm).filterMap fun ((s, i), c) =>
    if i == idx677 || s.weight == 0 then none
    else c.map fun _ => s.weight).sum

/-- The whole decision `analyse` publishes. -/
structure Summary where
  /-- `net_methylation_capacity`, or `none` when nothing was scored. -/
  nmc : Option Nat
  /-- `nmc_coverage_pct`: the panel weight behind the capacity, in whole
      percent. The panel's positive weights add to 1.00, so this is the
      denominator in hundredths. -/
  coverage : Nat
  /-- `bh4_axis_capacity`, withheld when the measured SNPs do not settle it. -/
  bh4 : Option Nat
  /-- `mthfr_combined_activity`, likewise. -/
  mthfr : Option Nat
  /-- `mthfr_compound_heterozygous`: `some false` when it is ruled out even
      though a SNP is missing, `none` when the missing SNP could decide it. -/
  compoundHet : Option Bool
  dopamine : Option Impact
  serotonin : Option Impact
  status : Bh4Status ⊕ Unit
  deriving DecidableEq, Repr

/-- The total positive panel weight in hundredths, which `analyse` divides the
assessed weight by to get `nmc_coverage_pct`. -/
def totalWeight : Nat := (panel.filterMap fun s =>
  if s.weight == 0 then none else some s.weight).sum

def analyse (asm : Assessment) : Summary :=
  let mthfrCands := mthfrCandidates asm
  let mthfr := resolved mthfrCands
  let bh4Cands := bh4Candidates asm
  let num := loopNumerator asm + (match mthfr with
                                  | some act => act * rs1801133.weight
                                  | none => 0)
  let den := loopDenominator asm + (match mthfr with
                                    | some _ => rs1801133.weight
                                    | none => 0)
  { nmc := if den == 0 then none else some (roundHalfEven num den)
    coverage := roundHalfEven (den * 100) totalWeight
    bh4 := resolved bh4Cands
    mthfr := mthfr
    compoundHet := resolved (compoundHetCandidates asm)
    dopamine := resolvedBand bh4Cands dopamineImpact
    serotonin := resolvedBand bh4Cands serotoninImpact
    status := match resolvedBand bh4Cands bh4Status with
              | some b => Sum.inl b
              | none => Sum.inr () }

/-! ## The input spaces

The call space is the whole product of the panel with every genotype the model
covers. The capacity space is not a whole product: 4⁹ assessments is 262,144,
which the kernel cannot enumerate in reasonable time, so it is built as a full
product over the three SNPs that decide the published MTHFR and BH4 figures
against a declared set of backgrounds for the other six. The rules that should
hold past that set — monotonicity, the coverage identity, the 0–100 bound — are
proved for every assessment in `Rules.lean` instead, by induction, and marked
*(all inputs)*.
-/

/-- Every risk-count state a SNP can be in. -/
def states : List (Option Nat) := [none, some 0, some 1, some 2]

/-- The three SNPs that decide `mthfr_combined_activity`, `bh4_axis_capacity`
and the two neurotransmitter bands: rs1801133, rs1801131 and rs1801394. Nothing
else in the panel can move any of them, so this part of the space is a full
product and the band rules are exhaustive over it. -/
def axisPrefixes : List Assessment :=
  states.flatMap fun a => states.flatMap fun b => states.map fun c => [a, b, c]

/-- The backgrounds for the remaining six SNPs: the four uniform vectors, plus
every single SNP in every state against an all-untyped background and against an
all-wildtype one. Every (SNP, state) pair therefore appears in both a covered
and an uncovered context. -/
def tailBackgrounds : List Assessment :=
  let tail := 6
  let uniform := states.map fun s => List.replicate tail s
  let varied := (List.range tail).flatMap fun i =>
    states.flatMap fun v =>
      [(List.replicate tail none).set i v, (List.replicate tail (some 0)).set i v]
  uniform ++ varied

def allInputs : List Assessment :=
  axisPrefixes.flatMap fun pre => tailBackgrounds.map fun tail => pre ++ tail

end ClawBio.Methylation
