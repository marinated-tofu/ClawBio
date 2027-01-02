import ClawBio.Phewas.Statuses

/-!
# Cross-biobank replication verdicts, in Lean

A mirror of the comparison layer of `skills/snp-phewas/`:

* `snp_phewas_replication.cell_signal` — what one biobank's cell contributes to a
  comparison: tested or not, significant or not, and which direction;
* `snp_phewas_replication.verdict` — the verdict for a pair of cells;
* `snp_phewas_replication.three_way` — the class for three cells, and which pair
  replicates when two of three do;
* `snp_phewas_replication.classify_pairs` — which dataset pairs are comparable at
  all, and when the three-way summary is withheld;
* `snp_phewas_orient.orient` and `.apply`, and the block of
  `snp_phewas_lookup._row_for` that uses them — how a source record is
  re-expressed on the Open Targets effect allele before any direction is
  compared.

## Units, and what the kernel is not being asked to believe

**Significance is modelled as a comparison on the −log10 scale.** The shipped
code computes `p = 10.0 ** (-row.neglog10_p)` and asks `p < alpha`, where
`alpha = 0.05 / n_shared`. Neither the power nor the division has an exact
fixed-unit counterpart, so the model carries `neglog10_p` as a whole number of
hundredths of a −log10 unit on `Int` and asks `neglog10_p > sigThreshold` for an
**abstract** threshold in the same units. The two are the same question:
`x ↦ 10^(-x)` is strictly decreasing, so `10^(-q) < 10^(-t)` exactly when
`q > t`. What the model therefore does **not** cover is the arithmetic that
produces `alpha` — the Bonferroni division, `n_shared` and the rule that an
outage must not shrink the denominator. Those are the skill's own tests'
business and are recorded in `formal/invariants/snp-phewas.json`. This is the
same split `formal/README.md` describes for gwas-prs and prs-abstain.

**An effect size is a whole number of abstract units on `Int`.** Only its sign
and whether it is zero ever reach a verdict (`sign = None if beta is None or
beta == 0 else ...`), so the unit does not matter; the model uses thousandths to
say so plainly. `none` is an effect size the row does not carry — withheld,
censored, or never read — which is a different thing from zero, and the rules
below turn on that difference.

## What is outside the model

* `n_shared`, `alpha` and `alpha_3`: see above.
* The harmonized-outcome crosswalk — which outcome of one biobank is the same
  outcome as another's — and the row sort order.
* `sample_overlap`'s declared participant groups. The model takes "these two
  datasets share participants" as a `Bool` per pair and proves what follows from
  it; which pairs that is comes from `datasets.yaml` and is checked by the
  skill's own tests.
* The plain-language labels, the figures and `replication.tsv`.
* `CROSS_ANCESTRY_NOTE`. The note rides alongside a compared pair and the skill
  claims it "never changes a verdict"; in the model that is a fact about the
  type, since `verdict` takes two signals and nothing else.
-/

namespace ClawBio.Phewas

/-! ## One cell -/

inductive Sign where
  | positive
  | negative
  deriving DecidableEq, Repr

def signValue : Sign → Int
  | Sign.positive => 1
  | Sign.negative => -1

/-- One biobank's cell for one harmonized outcome: the row, or `none` when that
dataset's catalog has no counterpart read for it at all. `neglogP` is in
hundredths of a −log10 unit and `beta` in abstract thousandths. -/
structure Row where
  status : Status
  neglogP : Option Int
  beta : Option Int
  deriving DecidableEq, Repr

abbrev Cell := Option Row

/-- `CellSignal`. A cell that was not tested carries the no-comparison verdict it
forces and nothing else, which is why the two are one inductive here rather than
a record with fields that contradict each other. -/
inductive Signal where
  | missing (kind : NoComparison)
  | tested (significant : Bool) (sign : Option Sign)
  deriving DecidableEq, Repr

def allSignals : List Signal :=
  [Signal.missing NoComparison.notReadInOne,
   Signal.missing NoComparison.lowConfidenceInOne,
   Signal.missing NoComparison.notTestedInOne,
   Signal.tested false none,
   Signal.tested false (some Sign.positive),
   Signal.tested false (some Sign.negative),
   Signal.tested true none,
   Signal.tested true (some Sign.positive),
   Signal.tested true (some Sign.negative)]

def isTested : Signal → Bool
  | Signal.missing _ => false
  | Signal.tested _ _ => true

def isSignificant : Signal → Bool
  | Signal.missing _ => false
  | Signal.tested s _ => s

def signOf : Signal → Option Sign
  | Signal.missing _ => none
  | Signal.tested _ g => g

/-- `sign = None if beta is None or beta == 0 else (1 if beta > 0 else -1)`. An
effect size of exactly zero carries no direction, which is not the same as
carrying the direction "zero". -/
def signOfBeta : Option Int → Option Sign
  | none => none
  | some b => if b = 0 then none else if b > 0 then some Sign.positive else some Sign.negative

/-- `cell_signal`. `missingKind` is consulted only where `usable` is false, which
is why its value for `ok` and for the API-censored status is never read. -/
def cellSignal (c : Cell) : Signal :=
  match c with
  | none => Signal.missing missingKindOfNoRow
  | some r =>
    if !usable r.status then Signal.missing (missingKind r.status)
    else
      match r.neglogP with
      | none => Signal.tested false none
      | some q =>
        if r.status == Status.aboveApiReportingThreshold then Signal.tested false none
        else Signal.tested (decide (q > sigThreshold)) (signOfBeta r.beta)

/-! ## A pair of cells -/

inductive Verdict where
  | replicates
  | concordantOneSignificant
  | discordant
  | singleDatasetSignal
  | directionUnknown
  | bothNull
  | noComparison (kind : NoComparison)
  deriving DecidableEq, Repr

def verdictName : Verdict → String
  | Verdict.replicates => "replicates"
  | Verdict.concordantOneSignificant => "concordant_one_significant"
  | Verdict.discordant => "discordant"
  | Verdict.singleDatasetSignal => "single_dataset_signal"
  | Verdict.directionUnknown => "direction_unknown"
  | Verdict.bothNull => "both_null"
  | Verdict.noComparison k => noComparisonName k

/-- `next(v for v in NO_COMPARISON if v in kinds)`: the earliest kind in the
fixed order wins. Symmetric in its two arguments because the Python builds a
set. -/
def worstKind (a b : NoComparison) : NoComparison :=
  if noComparisonRank a ≤ noComparisonRank b then a else b

/-- `verdict`. -/
def verdict : Signal → Signal → Verdict
  | Signal.missing k₁, Signal.missing k₂ => Verdict.noComparison (worstKind k₁ k₂)
  | Signal.missing k, Signal.tested _ _ => Verdict.noComparison k
  | Signal.tested _ _, Signal.missing k => Verdict.noComparison k
  | Signal.tested s₁ g₁, Signal.tested s₂ g₂ =>
    if s₁ && s₂ then
      match g₁, g₂ with
      | some a, some b => if a = b then Verdict.replicates else Verdict.discordant
      | _, _ => Verdict.directionUnknown
    else if s₁ || s₂ then
      let sigSign := if s₁ then g₁ else g₂
      let otherSign := if s₁ then g₂ else g₁
      match sigSign, otherSign with
      | some a, some b =>
        if a = b then Verdict.concordantOneSignificant else Verdict.singleDatasetSignal
      | _, _ => Verdict.singleDatasetSignal
    else Verdict.bothNull

/-- The verdicts that say a comparison could not be made. -/
def saysNoComparison : Verdict → Bool
  | Verdict.noComparison _ => true
  | _ => false

/-- The verdicts that claim the two cells agree about something. `both_null` is
one of them: "tested in both, significant in neither" is an agreement, and is
exactly what a missing cell must never be read as. -/
def claimsAgreement : Verdict → Bool
  | Verdict.replicates => true
  | Verdict.concordantOneSignificant => true
  | Verdict.bothNull => true
  | _ => false

/-! ## Three cells -/

inductive ThreeWay where
  | replicatesInAllThree
  | replicatesInTwo
  | discordant
  | directionUnknown
  | significantInOneOnly
  | nullInAllThree
  | noComparison (kind : NoComparison)
  deriving DecidableEq, Repr

def threeWayName : ThreeWay → String
  | ThreeWay.replicatesInAllThree => "replicates_in_all_three"
  | ThreeWay.replicatesInTwo => "replicates_in_two"
  | ThreeWay.discordant => "discordant"
  | ThreeWay.directionUnknown => "direction_unknown"
  | ThreeWay.significantInOneOnly => "significant_in_one_only"
  | ThreeWay.nullInAllThree => "null_in_all_three"
  | ThreeWay.noComparison k => noComparisonName k

/-- The indices of the significant cells, in ascending order, as
`[i for i, x in enumerate(cells) if x.significant]`. -/
def significantIndices (a b c : Signal) : List Nat :=
  (if isSignificant a then [0] else []) ++ (if isSignificant b then [1] else []) ++
    (if isSignificant c then [2] else [])

def signAt (a b c : Signal) : Nat → Option Sign
  | 0 => signOf a
  | 1 => signOf b
  | _ => signOf c

/-- The signal at an index, the companion of `signAt` for rules that need the
whole cell rather than only its direction. -/
def signalAt (a b c : Signal) : Nat → Signal
  | 0 => a
  | 1 => b
  | _ => c

/-- `three_way`, returning the class and, when two of three replicate, the pair
of indices named beside it. -/
def threeWay (a b c : Signal) : ThreeWay × Option (Nat × Nat) :=
  if !(isTested a && isTested b && isTested c) then
    let kinds :=
      (match a with | Signal.missing k => [k] | _ => []) ++
      (match b with | Signal.missing k => [k] | _ => []) ++
      (match c with | Signal.missing k => [k] | _ => [])
    (ThreeWay.noComparison (kinds.foldl worstKind NoComparison.notTestedInOne), none)
  else
    let sig := significantIndices a b c
    let signs := sig.map (signAt a b c)
    if sig.length ≥ 2 && signs.contains (some Sign.positive) &&
        signs.contains (some Sign.negative) then
      (ThreeWay.discordant, none)
    else if sig.length ≥ 2 && signs.contains none then (ThreeWay.directionUnknown, none)
    else if sig.length = 3 then (ThreeWay.replicatesInAllThree, none)
    else if sig.length = 2 then (ThreeWay.replicatesInTwo, some (sig[0]!, sig[1]!))
    else if sig.length = 1 then (ThreeWay.significantInOneOnly, none)
    else (ThreeWay.nullInAllThree, none)

def threeWayClass (a b c : Signal) : ThreeWay := (threeWay a b c).1

def threeWayPair (a b c : Signal) : Option (Nat × Nat) := (threeWay a b c).2

/-! ## Which dataset pairs are comparable at all

`classify_pairs`. A pair whose datasets share participants is never compared: it
has no threshold, no verdicts, no counts and no strip, and with three datasets it
withholds the three-way summary. The model takes "these two share participants"
as a `Bool` per pair; where that comes from is `datasets.yaml`. -/

/-- The three pairs of a three-dataset lookup, in `combinations(ids, 2)` order. -/
inductive Pair where
  | ab
  | ac
  | bc
  deriving DecidableEq, Repr

def allPairs : List Pair := [Pair.ab, Pair.ac, Pair.bc]

def pairName : Pair → String × String
  | Pair.ab => ("a", "b")
  | Pair.ac => ("a", "c")
  | Pair.bc => ("b", "c")

/-- Which of the three pairs share participants. -/
structure Overlaps where
  ab : Bool
  ac : Bool
  bc : Bool
  deriving DecidableEq, Repr

def overlapping (o : Overlaps) : Pair → Bool
  | Pair.ab => o.ab
  | Pair.ac => o.ac
  | Pair.bc => o.bc

def comparedPairs (o : Overlaps) : List Pair := allPairs.filter fun p => !overlapping o p

def excludedPairs (o : Overlaps) : List Pair := allPairs.filter fun p => overlapping o p

/-- `three_way_withheld`: with three datasets, any pair that shares participants
withholds the three-way summary. -/
def threeWayWithheld (o : Overlaps) : Bool := (excludedPairs o).length > 0

/-- The verdict a pair is given, or `none` when the pair is not compared at all.
A pair that is not compared has no verdict — not a verdict of "no comparison",
which would put it in the counts. -/
def pairVerdict (o : Overlaps) (p : Pair) (x y : Signal) : Option Verdict :=
  if overlapping o p then none else some (verdict x y)

/-! ## Putting a source record on the target effect allele

`snp_phewas_orient.orient` and `.apply`, then the block of `_row_for` that uses
them. This is where "the same allele" is enforced: a record is compared only once
it has been re-expressed on the Open Targets effect allele, or refused. -/

inductive Base where
  | A
  | C
  | G
  | T
  deriving DecidableEq, Repr

def allBases : List Base := [Base.A, Base.C, Base.G, Base.T]

def baseName : Base → String
  | Base.A => "A"
  | Base.C => "C"
  | Base.G => "G"
  | Base.T => "T"

def complementBase : Base → Base
  | Base.A => Base.T
  | Base.C => Base.G
  | Base.G => Base.C
  | Base.T => Base.A

/-- `t in PALINDROMIC_PAIRS`: the target's own alleles are strand-ambiguous when
one is the complement of the other. -/
def isPalindromic (tRef tAlt : Base) : Bool := complementBase tRef == tAlt

/-- `Orientation`. -/
structure Orientation where
  matched : Bool
  flip : Bool
  palindromic : Bool
  withheld : Bool
  deriving DecidableEq, Repr

/-- `reference_anchored_in_order`: both sides list the alleles in the same
(reference, alternative) order. -/
def referenceAnchoredInOrder (sRef sAlt tRef tAlt : Base) : Bool :=
  (sRef == tRef) && (sAlt == tAlt)

/-- `orient`. -/
def orient (sRef sAlt tRef tAlt : Base) : Orientation :=
  let palin := isPalindromic tRef tAlt
  if sRef == tRef && sAlt == tAlt then
    { matched := true, flip := false, palindromic := palin, withheld := false }
  else if sRef == tAlt && sAlt == tRef then
    if palin && !referenceAnchoredInOrder sRef sAlt tRef tAlt then
      { matched := true, flip := false, palindromic := true, withheld := true }
    else
      { matched := true, flip := true, palindromic := palin, withheld := false }
  else
    { matched := false, flip := false, palindromic := palin, withheld := false }

/-- `apply`, for the effect size. A withheld direction is `none`, a swapped order
negates, and a matching order keeps. -/
def applyBeta (o : Orientation) (beta : Option Int) : Option Int :=
  if o.withheld then none
  else if o.flip then beta.map (fun b => -b)
  else beta

/-- The block of `_row_for` that puts one source record on the target effect
allele and hands the result to the replication layer. `sourceWithheld` is a
direction the source itself could not orient (the GWAS Catalog's `hm_code` 9 and
14-18). `neglogP` is carried through untouched: a p-value does not depend on
which allele the effect is expressed on. -/
def orientedRow (sRef sAlt tRef tAlt : Base) (st : Status) (sourceBeta neglogP : Option Int)
    (sourceWithheld : Bool) : Row :=
  let o := orient sRef sAlt tRef tAlt
  if !o.matched then
    { status := Status.alleleMismatch, neglogP := none, beta := none }
  else if !testedStatus st then
    { status := st, neglogP := none, beta := none }
  else
    let withheld := o.withheld || sourceWithheld
    { status := st, neglogP := neglogP,
      beta := if withheld then none else applyBeta o sourceBeta }

/-- `row.allele_flip_applied`. -/
def flipApplied (sRef sAlt tRef tAlt : Base) (st : Status) (sourceWithheld : Bool) : Bool :=
  let o := orient sRef sAlt tRef tAlt
  o.matched && testedStatus st && o.flip && !(o.withheld || sourceWithheld)

/-- `row.direction_withheld_reason` as a `Bool`: the reason string itself is
outside the model. -/
def directionWithheld (sRef sAlt tRef tAlt : Base) (st : Status) (sourceWithheld : Bool) : Bool :=
  let o := orient sRef sAlt tRef tAlt
  o.matched && testedStatus st && (o.withheld || sourceWithheld)

/-! ## The input spaces

Six, pinned by `inputCount` and `inputsComplete` in `Rules.lean`. -/

def neglogPGrid : List (Option Int) :=
  [none, some 0, some (sigThreshold - 1), some sigThreshold, some (sigThreshold + 1), some 5000]

def betaGrid : List (Option Int) := [none, some (-1000), some 0, some 1000]

/-- Space 1: no counterpart at all, then every status against every −log10 p
against every effect size. -/
def allCells : List Cell :=
  none :: allStatuses.flatMap fun st =>
    neglogPGrid.flatMap fun q =>
      betaGrid.map fun b => some { status := st, neglogP := q, beta := b }

/-- A row that produces a given signal: the witness the export script's
`signal_specs` builds, so the pair and triple spaces can be replayed through the
real `cell_signal`. For a missing kind it is the first unusable status that
forces that kind; for a tested cell it is `ok` at a −log10 p either side of the
threshold with an effect size of the right sign. -/
def statusForKind (k : NoComparison) : Status :=
  (allStatuses.filter fun s => !usable s && missingKind s == k).headD Status.ok

def specRow : Signal → Row
  | Signal.missing k => { status := statusForKind k, neglogP := none, beta := none }
  | Signal.tested sig g =>
    { status := Status.ok,
      neglogP := some (if sig then sigThreshold + 1 else sigThreshold - 1),
      beta := match g with
              | none => none
              | some Sign.positive => some 1000
              | some Sign.negative => some (-1000) }

/-- Space 2: every ordered pair of the nine signals. -/
def allSignalPairs : List (Signal × Signal) :=
  allSignals.flatMap fun a => allSignals.map fun b => (a, b)

/-- Space 3: every ordered triple of the nine signals. -/
def allSignalTriples : List (Signal × Signal × Signal) :=
  allSignals.flatMap fun a => allSignals.flatMap fun b => allSignals.map fun c => (a, b, c)

/-- Space 4: every source/target allele quadruple. -/
def allOrientations : List (Base × Base × Base × Base) :=
  allBases.flatMap fun sr => allBases.flatMap fun sa =>
    allBases.flatMap fun tr => allBases.map fun ta => (sr, sa, tr, ta)

/-- The five orientation cases the oriented-row space is built from: same order,
swapped order, the same two for a strand-ambiguous pair, and a different variant
at the position. -/
def orientCases : List (Base × Base × Base × Base) :=
  [(Base.C, Base.T, Base.C, Base.T),
   (Base.T, Base.C, Base.C, Base.T),
   (Base.A, Base.T, Base.A, Base.T),
   (Base.T, Base.A, Base.A, Base.T),
   (Base.A, Base.G, Base.C, Base.T)]

/-- Space 5: a source record put on the target allele and then read as a cell.
Every source record is significant, so a direction lost in orientation shows up
in the verdict rather than being masked by a null. -/
structure OrientedInput where
  alleles : Base × Base × Base × Base
  status : Status
  sourceBeta : Option Int
  sourceWithheld : Bool
  deriving DecidableEq, Repr

def allOrientedInputs : List OrientedInput :=
  orientCases.flatMap fun al =>
    allStatuses.flatMap fun st =>
      betaGrid.flatMap fun b =>
        [false, true].map fun w =>
          { alleles := al, status := st, sourceBeta := b, sourceWithheld := w }

def rowOf (i : OrientedInput) : Row :=
  orientedRow i.alleles.1 i.alleles.2.1 i.alleles.2.2.1 i.alleles.2.2.2 i.status i.sourceBeta
    (some (sigThreshold + 1)) i.sourceWithheld

/-- Space 6: which of the three pairs of a three-dataset lookup share
participants. -/
def allOverlaps : List Overlaps :=
  [false, true].flatMap fun ab =>
    [false, true].flatMap fun ac =>
      [false, true].map fun bc => { ab := ab, ac := ac, bc := bc }

end ClawBio.Phewas
