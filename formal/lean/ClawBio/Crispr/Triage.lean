import ClawBio.Crispr.Thresholds

/-!
# crispr-screen-triage's gene triage, in Lean

A mirror of how `skills/crispr-screen-triage/crispr_screen_triage.py` turns
guide-level log2 fold changes plus two user-supplied annotations into a gene's
priority score and its `high` / `medium` / `watch` label: `_median`, the
score in `triage_genes`, and `_priority`.

Deliberately **not** mirrored: `load_counts` (CSV parsing and the numeric
coercion), the per-guide `log2((treatment + 1) / (control + 1))` itself (no
logarithm on `Int`), the gene sort order, and every writer in the module.
`tests/formal/test_crispr_conformance.py` realises each log2 fold change here
as a real count pair and replays it through the real `triage_genes`, so the
subject of these proofs is the shipped behaviour and not an idealisation of it.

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

## Why the enumerated space is the whole space

`priority` is a step function of two numbers: the score, against
`mediumScore` and `highScore`, and the median, against `highMedian2`. A step
function cannot change between two adjacent boundaries, so the only values
that can distinguish one implementation from another are each boundary and
one step either side of it. `medianValues2` lists exactly that: the median
cutoff and its neighbours, and the medians that put the score precisely on
`highScore` and on `mediumScore` for one of the enumerated annotation pairs,
with their neighbours. `Rules.lean` does not rest on that argument alone — it
also proves the monotonicity and boundary rules for *every* `Int`, so a future
weight that makes new scores reachable cannot invalidate them.
-/

namespace ClawBio.Crispr

/-- A gene as the triage layer sees it: the guide log2 fold changes in
thousandths, and the mean of each annotation, also in thousandths. The
annotations are means over the gene's guides in the Python; the conformance
test gives every guide of a gene the same value, so the mean is exact. -/
structure Gene where
  lfcs : List Int
  ess : Int
  drug : Int
  deriving DecidableEq, Repr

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
the score. -/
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

def scoreOfGene (g : Gene) : Int := scoreOf (median2 g.lfcs) g.ess g.drug

def priorityOf (g : Gene) : Priority := priority (scoreOfGene g) (median2 g.lfcs)

def rankOf (g : Gene) : Nat := rank (priorityOf g)

/-- Python's strings. Used only by the JSON emitter; nothing is proved about
it, because `String` comparison is not what the rules are about. -/
def render : Priority → String
  | Priority.high => "high"
  | Priority.medium => "medium"
  | Priority.watch => "watch"

/-! ### The input space -/

/-- How a gene's guides straddle its median, which also fixes the guide count.
`one` and `threeFlanked` need an even `median2`, since an odd number of guides
has a guide *on* the median. -/
inductive Shape where
  | one
  | two
  | threeFlanked
  | fourFlanked
  deriving DecidableEq, Repr

def shapeName : Shape → String
  | Shape.one => "one"
  | Shape.two => "two"
  | Shape.threeFlanked => "three_flanked"
  | Shape.fourFlanked => "four_flanked"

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

/-- Twice the median, in thousandths.

`-2000` is the `median_log2fc <= -1.0` cutoff. `-4000` puts the score exactly
on `highScore` when druggability is 1.000 and essentiality 0
(0.55·2.00 + 0.25·1.00 = 1.35), and `-2500` puts it exactly on `mediumScore`
when druggability is 0.250 (0.55·1.25 + 0.25·0.25 = 0.75). Each appears with
one half-thousandth either side. `0` and the positive values cover the
enrichment side of `depletion2`, and `-6000` sits past every boundary. -/
def medianValues2 : List Int :=
  [-6000, -4001, -4000, -3999, -2501, -2500, -2499, -2001, -2000, -1999, 0, 2000, 4000]

/-- Mean essentiality and mean druggability, in thousandths. The in-range end
points and quarter points of the documented 0-to-1 annotation, plus 3.250:
`load_counts` accepts any float, and nothing downstream checks the range.
Every value is a dyadic fraction, so the Python's mean over up to four equal
guides is exact and the conformance test can demand equality. -/
def essValues : List Int := [0, 250, 500, 1000]

def drugValues : List Int := [0, 250, 500, 1000, 3250]

structure Input where
  shape : Shape
  median2 : Int
  ess : Int
  drug : Int
  deriving DecidableEq, Repr

def geneOf (i : Input) : Gene :=
  { lfcs := (lfcsOf i.shape i.median2).getD [], ess := i.ess, drug := i.drug }

/-- Every shape, median, essentiality and druggability whose shape can carry
that median. -/
def allInputs : List Input :=
  [Shape.one, Shape.two, Shape.threeFlanked, Shape.fourFlanked].flatMap fun s =>
    medianValues2.flatMap fun m =>
      if (lfcsOf s m).isNone then [] else
        essValues.flatMap fun e =>
          drugValues.map fun d =>
            { shape := s, median2 := m, ess := e, drug := d }

/-- One gene outside the grid above, kept because a theorem in `Findings.lean`
needs it: a single guide read 20 times in the control and 0 times after
treatment. `round(log2(1 / 21), 3)` is `-4.392`, and the 20 reads in total are
under the `lowCountReads` cutoff, so the guide carries `low_count = True`.
Both annotations are 0, so nothing but the dropout drives the call. -/
def lowCoverageGene : Input :=
  { shape := Shape.one, median2 := -8784, ess := 0, drug := 0 }

/-- What the conformance test and the JSON table cover. -/
def tableInputs : List Input := allInputs ++ [lowCoverageGene]

end ClawBio.Crispr
