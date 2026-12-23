import ClawBio.Crispr.Thresholds

/-!
# crispr-screen-triage's gene triage, in Lean

A mirror of how `skills/crispr-screen-triage/crispr_screen_triage.py` turns
guide-level log2 fold changes, per-guide coverage and two user-supplied
annotations into a gene's priority score, its `high` / `medium` / `watch`
label and the reason a label was withheld: `_median`, the score in
`triage_genes`, the evidence gate, and `_priority`.

Deliberately **not** mirrored: `load_counts` (CSV parsing and the numeric
coercion), the per-guide `log2((treatment + 1) / (control + 1))` itself (no
logarithm on `Int`), the gene sort order, and every writer in the module.
`tests/formal/test_crispr_conformance.py` realises each log2 fold change here
as a real count pair, at a read depth that gives it the coverage this model
says it has, and replays it through the real `triage_genes`, so the subject of
these proofs is the shipped behaviour and not an idealisation of it.

## Units

Everything is on `Int`. Floating point would make the monotonicity theorems
about the wrong thing: `0.55 * x` is not monotone in a representation that
rounds, and a threshold comparison on a float is exactly where such a rounding
shows up.

* **Guide log2 fold changes and both annotations: thousandths.** This is not a
  chosen approximation. `triage_genes` stores `round(log2fc, 3)` and medians
  *that*, so a thousandth is the real grid the Python works on.
* **The median: half-thousandths**, i.e. the field `median2` is twice the
  median in thousandths. An even number of guides averages the middle two, and
  that average is a half-thousandth; carrying it doubled keeps it exact.
* **The score: millionths.** `275 * dep2 + 250 * drug + 200 * ess` is exactly
  `0.55 * dep + 0.25 * drug + 0.20 * ess` at these units;
  `formal/scripts/export_crispr.py` derives those three coefficients from the
  Python's weights and refuses to generate a file if a new weight stops being
  a whole number of millionths.

Values the Python refuses are not in the model: `load_counts` and
`triage_genes` reject a non-finite count or annotation, a negative count and
an annotation outside `annotationMin` to `annotationMax`, so there is no `NaN`
to model and `essValues` and `drugValues` stay inside the documented range.

## Why the enumerated space is the whole space

`priority` is a step function of two numbers: the score, against
`mediumScore` and `highScore`, and the median, against `highMedian2`. A step
function cannot change between two adjacent boundaries, so the only values
that can distinguish one implementation from another are each boundary and
one step either side of it. `medianValues2` lists exactly that: the median
cutoff and its neighbours, and the medians that put the score precisely on
`highScore` and on `mediumScore` for one of the enumerated annotation pairs,
with their neighbours. The evidence gate is a step function of one count
against `minWellCoveredGuides`, so `coveredValues` stops at that cutoff, and
`Rules.gateIsAStepAtTheCutoff` proves no larger count can behave differently.
`Rules.lean` does not rest on that argument alone — the monotonicity, gate and
boundary rules are proved for *every* `Int` and every `Gene`, so a future
weight that makes new scores reachable cannot invalidate them.
-/

namespace ClawBio.Crispr

/-- One guide, as the triage layer sees it: its log2 fold change in
thousandths, and whether it clears `lowCountReads` across both conditions.
Coverage is a function of the raw counts, which the model does not carry, so
it is an input here; the conformance test realises it with real counts. -/
structure Guide where
  lfc : Int
  wellCovered : Bool
  deriving DecidableEq, Repr

/-- A gene: its guides, and the mean of each annotation in thousandths. The
annotations are means over the gene's guides in the Python; the conformance
test gives every guide of a gene the same value, so the mean is exact. -/
structure Gene where
  guides : List Guide
  ess : Int
  drug : Int
  deriving DecidableEq, Repr

def lfcsOfGene (g : Gene) : List Int := g.guides.map Guide.lfc

/-- `guide_count`. -/
def guideCount (g : Gene) : Nat := g.guides.length

/-- `well_covered_guides`: `guide_count - low_count_guides`. -/
def wellCoveredCount (g : Gene) : Nat :=
  (g.guides.filter (fun x => x.wellCovered)).length

/-! ### `_median`

Python sorts and takes the middle, or averages the middle two. Lean's
`List.mergeSort` is well-founded recursive and does not reduce in the kernel,
so the sort is written out here as an insertion sort, which is structural. It
is only ever applied to lists of at most four guides. -/

def insertSorted (x : Int) : List Int → List Int
  | [] => [x]
  | y :: ys => if x ≤ y then x :: y :: ys else y :: insertSorted x ys

def sortInts : List Int → List Int
  | [] => []
  | x :: xs => insertSorted x (sortInts xs)

/-- Twice `_median`, in thousandths. Doubling makes the even case exact. -/
def median2 (xs : List Int) : Int :=
  let o := sortInts xs
  let n := o.length
  let mid := n / 2
  if n % 2 == 1 then 2 * o.getD mid 0
  else o.getD (mid - 1) 0 + o.getD mid 0

/-- The gene's median, doubled. `_median` is taken over every guide, not only
the well-covered ones; whether it should be is an open question recorded in
`SKILL.md`, not a defect, so the mirror follows the code. -/
def medianOf (g : Gene) : Int := median2 (lfcsOfGene g)

/-! ### The score and the label -/

/-- `max(0.0, -median_log2fc)`, doubled. Enrichment contributes nothing: the
skill scores a depletion screen, and `SKILL.md` says so. -/
def depletion2 (m2 : Int) : Int := max 0 (-m2)

/-- `0.55 * depletion + 0.25 * druggability + 0.20 * essentiality`, in
millionths. -/
def scoreOf (m2 ess drug : Int) : Int :=
  depletionCoeff * depletion2 m2 + druggabilityCoeff * drug + essentialityCoeff * ess

inductive Priority where
  | watch
  | medium
  | high
  deriving DecidableEq, Repr

/-- `_priority`. High needs both the score and the median; medium needs only
the score. Unchanged by the evidence gate, which wraps it rather than
altering it: the score a gene is given is the same either way. -/
def priority (score m2 : Int) : Priority :=
  if score ≥ highScore && m2 ≤ highMedian2 then Priority.high
  else if score ≥ mediumScore then Priority.medium
  else Priority.watch

/-- The labels in order, so a rule can say "never a weaker call". -/
def rank : Priority → Nat
  | Priority.watch => 0
  | Priority.medium => 1
  | Priority.high => 2

/-- `top_hits` keeps the high and medium genes. -/
def isTopHit (p : Priority) : Bool := p != Priority.watch

/-- `priority_reason`: why the gene was held at `watch` whatever its score. -/
inductive Reason where
  | none
  | insufficientGuides
  | lowCoverage
  deriving DecidableEq, Repr

/-- The evidence gate. A gene needs `minWellCoveredGuides` guides above the
read cutoff before the score is allowed to call it a hit. Too few guides at
all is reported apart from too few well-covered ones, because they are
different problems for whoever reads the table. -/
def reasonOf (g : Gene) : Reason :=
  if guideCount g < minWellCoveredGuides then Reason.insufficientGuides
  else if wellCoveredCount g < minWellCoveredGuides then Reason.lowCoverage
  else Reason.none

def scoreOfGene (g : Gene) : Int := scoreOf (medianOf g) g.ess g.drug

def priorityOf (g : Gene) : Priority :=
  if reasonOf g == Reason.none then priority (scoreOfGene g) (medianOf g)
  else Priority.watch

def rankOf (g : Gene) : Nat := rank (priorityOf g)

/-- Python's strings. Used only by the JSON emitter; nothing is proved about
them, because `String` comparison is not what the rules are about. -/
def render : Priority → String
  | Priority.high => "high"
  | Priority.medium => "medium"
  | Priority.watch => "watch"

def renderReason : Reason → String
  | Reason.none => ""
  | Reason.insufficientGuides => "insufficient_guides"
  | Reason.lowCoverage => "low_coverage"

/-! ### The input space -/

/-- How a gene's guides straddle its median, which also fixes the guide count.
The shapes that put a guide *on* the median need an even `median2`.

The `flat` shapes exist for the coverage family: every guide carries the same
fold change, so a shallow guide and a deep one can both realise it. A guide
under `lowCountReads` has fewer than a hundred reads to express a ratio with,
which is three orders too coarse for an arbitrary thousandth, so the coverage
family uses the few fold changes a shallow guide can land on exactly. -/
inductive Shape where
  | one
  | two
  | threeFlanked
  | fourFlanked
  | flatTwo
  | flatThree
  deriving DecidableEq, Repr

def shapeName : Shape → String
  | Shape.one => "one"
  | Shape.two => "two"
  | Shape.threeFlanked => "three_flanked"
  | Shape.fourFlanked => "four_flanked"
  | Shape.flatTwo => "flat_two"
  | Shape.flatThree => "flat_three"

/-- A guide far outside every threshold, used to flank a median. Its purpose
is to check that `_median` really ignores the extremes: a mean would not. -/
def flank : Int := 9000

/-- The guide log2 fold changes of a shape with median `m2 / 2`, or `none`
when the shape cannot represent that median. The two-guide cases use
`[m2 + 1000, -1000]`, a pair summing to `m2`, so one guide is enriched while
the gene is depleted. -/
def lfcsOf (s : Shape) (m2 : Int) : Option (List Int) :=
  match s with
  | Shape.one => if m2 % 2 == 0 then some [m2 / 2] else none
  | Shape.two => some [m2 + 1000, -1000]
  | Shape.threeFlanked => if m2 % 2 == 0 then some [-flank, m2 / 2, flank] else none
  | Shape.fourFlanked => some [-flank, m2 + 1000, -1000, flank]
  | Shape.flatTwo => if m2 % 2 == 0 then some [m2 / 2, m2 / 2] else none
  | Shape.flatThree => if m2 % 2 == 0 then some [m2 / 2, m2 / 2, m2 / 2] else none

/-- Twice the median, in thousandths.

`-2000` is the `median_log2fc <= -1.0` cutoff. `-4000` puts the score exactly
on `highScore` when druggability is 1.000 and essentiality 0
(0.55·2.00 + 0.25·1.00 = 1.35), and `-2500` puts it exactly on `mediumScore`
when druggability is 0.250 (0.55·1.25 + 0.25·0.25 = 0.75). Each appears with
one half-thousandth either side. `0` and the positive values cover the
enrichment side of `depletion2`, and `-6000` sits past every boundary. -/
def medianValues2 : List Int :=
  [-6000, -4001, -4000, -3999, -2501, -2500, -2499, -2001, -2000, -1999, 0, 2000, 4000]

/-- Twice the median, for the coverage family: fold changes a guide under
`lowCountReads` can express exactly. 0 is 0 reads against 0, -2.000 is 3
against 0, and -4.392 is 20 against 0 — the dropout that used to be called
`high` on one shallow guide. -/
def coverageMedians2 : List Int := [0, -4000, -8784]

/-- Mean essentiality and mean druggability, in thousandths: the end points
and quarter points of the range `load_counts` accepts. Every value is a dyadic
fraction, so the Python's mean over up to four equal guides is exact and the
conformance test can demand equality rather than a tolerance. -/
def essValues : List Int := [0, 250, 500, 1000]

def drugValues : List Int := [0, 250, 500, 750, 1000]

structure Input where
  shape : Shape
  median2 : Int
  ess : Int
  drug : Int
  /-- How many of the gene's guides clear `lowCountReads`. -/
  covered : Nat
  deriving DecidableEq, Repr

/-- The guides a shape and a median describe, with the first `covered` of them
well covered. Which guides are the covered ones cannot matter — the gate
counts them — and `Rules.callDependsOnlyOnMedianAndCounts` proves that it does
    not. -/
def guidesOf (i : Input) : List Guide :=
  ((lfcsOf i.shape i.median2).getD []).zipIdx.map fun (lfc, index) =>
    { lfc := lfc, wellCovered := index < i.covered }

def geneOf (i : Input) : Gene :=
  { guides := guidesOf i, ess := i.ess, drug := i.drug }

/-- **Family A: the score.** Every shape, median and annotation pair, with
every guide well covered, so nothing here is held back by the gate and the
rules about `_priority` are tested on genes that reach it. -/
def scoreInputs : List Input :=
  [Shape.one, Shape.two, Shape.threeFlanked, Shape.fourFlanked].flatMap fun s =>
    medianValues2.flatMap fun m =>
      match lfcsOf s m with
      | none => []
      | some lfcs =>
        essValues.flatMap fun e =>
          drugValues.map fun d =>
            { shape := s, median2 := m, ess := e, drug := d, covered := lfcs.length }

/-- **Family B: the gate.** One, two and three guides at the same fold change,
with every possible number of them well covered, against the same annotation
grid. `0` to `minWellCoveredGuides` is the whole gate: it is a step function
of the count, which `Rules.gateIsAStepAtTheCutoff` proves. -/
def coverageInputs : List Input :=
  [Shape.one, Shape.flatTwo, Shape.flatThree].flatMap fun s =>
    coverageMedians2.flatMap fun m =>
      match lfcsOf s m with
      | none => []
      | some lfcs =>
        (List.range (lfcs.length + 1)).flatMap fun k =>
          essValues.flatMap fun e =>
            drugValues.map fun d =>
              { shape := s, median2 := m, ess := e, drug := d, covered := k }

/-- What the conformance test and the JSON table cover. -/
def tableInputs : List Input := scoreInputs ++ coverageInputs

/-- Every median any input in the space uses, for the rules that substitute
one median for another. -/
def allMedians2 : List Int := medianValues2 ++ coverageMedians2

end ClawBio.Crispr
