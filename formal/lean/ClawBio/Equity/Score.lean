import ClawBio.Equity.Constants

/-!
# The HEIM Equity Score, in Lean

A mirror of the scoring and threshold layer of
`skills/equity-scorer/equity_scorer.py`: `normalise_pop_counts`,
`compute_representation_index`, `compute_heterozygosity_balance`,
`compute_fst_coverage`, `compute_geographic_spread` and the composite in
`compute_heim_score`, including the clamp and the rating bands.

Nothing upstream of those is modelled. VCF parsing, the population map, the
genotype matrix, `compute_allele_frequencies`, `compute_heterozygosity`,
`compute_pairwise_fst`, PCA, the figures, the report and the reproducibility
bundle are outside the model: they are either I/O or floating-point population
genetics, not decision logic. The heterozygosity that reaches the score is
therefore a free input here, as the per-population numbers `run_vcf_pipeline`
hands to `compute_heim_score` are.

## Why integers, and which integers

Python does all of this in `float`. Lean has no decidable equality on `Float`
that `decide` can use, and in any case float semantics would make the theorems
about the wrong thing: the claim worth proving is about the arithmetic the
metric intends, not about the last bit of an IEEE double.

So:

* the four components, each documented as a 0-1 fraction, are in
  **ten-thousandths** (`unit = 10000` is 1.0);
* the composite score, documented as 0-100 points, is in **hundredths of a
  point** (`scoreUnit = 10000` is 100.0);
* the weights are in hundredths.

`tests/formal/test_equity_conformance.py` replays every input in `allInputs`
through the real `compute_heim_score` and requires the Python float to agree
with the integer here to within half a unit of these scales.

## What cannot be modelled here

Three of the refusals the Python makes have no counterpart in `Int`: an
infinite heterozygosity, a heterozygosity above `hetDenominator`, and a
negative sample count. `Int` has no infinity, and a refusal is an exception
rather than a value. They are covered by
`skills/equity-scorer/tests/test_equity_properties.py`
(`test_infinite_het_is_refused`, `test_observed_het_passed_by_mistake_is_
refused`, `test_negative_het_is_refused`, `test_negative_sample_counts_are_
rejected`), and the enumerated heterozygosity values here stay inside the
range the Python accepts. A cohort with no samples *is* modelled, as
`heimScore` returning `none`.
-/

namespace ClawBio.Equity

/-- A cohort as `pop_counts`: a label and how many samples carry it. The real
dict can hold two labels that normalise to one population, and labels with no
samples, so neither is assumed here. -/
abbrev Cohort := List (Pop × Nat)

/-- `normalise_pop_counts`: normalise each label, merge the labels that become
equal, and drop a population with no samples. A label left behind with a count
of zero would otherwise be counted as a population and as a continent. -/
def normalised (c : Cohort) : List (Pop × Nat) :=
  (globalPops ++ [Pop.unknownUpper, Pop.other]).filterMap fun p =>
    let n := ((c.filter fun x => normalisePop x.1 == p).map Prod.snd).sum
    if n = 0 then none else some (p, n)

/-- Everything below works on an already-normalised cohort: `normalised` is
applied once per input in `components` and `heimScore` rather than inside each
helper. That is not cosmetic. Recomputing it per helper made the `decide`
proofs in `Rules.lean` run the kernel out of memory. -/
abbrev Counts := List (Pop × Nat)

def totalIn (ns : Counts) : Nat := (ns.map Prod.snd).sum

def countIn (ns : Counts) (p : Pop) : Nat :=
  ((ns.filter fun x => x.1 == p).map Prod.snd).sum

def cohortTotal (c : Cohort) : Nat := totalIn (normalised c)

def countOf (c : Cohort) (p : Pop) : Nat := countIn (normalised c) p

/-- `v / total` in ten-thousandths, rounded to nearest rather than truncated,
so the model never drifts more than half a unit from Python's float. -/
def frac (v t : Nat) : Int :=
  if t = 0 then 0 else ((2 * unit * (v : Int) + (t : Int)) / (2 * (t : Int)))

/-! ### `compute_representation_index`

`none` is the function's own "unreliable, do not use" answer, and
`compute_heim_score` scores it as 0. -/

/-- Samples whose ancestry is not one of the reference populations. `UNKNOWN`
is one such label and so is any label the reference does not know: a deviation
from a global proportion can only be measured against a population the
reference knows. -/
def unknownIn (ns : Counts) : Nat :=
  ((ns.filter fun x => !isReference x.1).map Prod.snd).sum

def unknownCount (c : Cohort) : Nat := unknownIn (normalised c)

/-- `unknown_fraction > 0.5`, compared exactly rather than through `frac`, so
the guard's boundary is not decided by a rounding. -/
def unknownUnreliable (c : Cohort) : Bool :=
  2 * unknownCount c > cohortTotal c

/-- `max_deviation`, taken over the samples whose ancestry is known, so that
unlabelled samples cannot flatter an over-represented population. -/
def maxDevIn (ns : Counts) : Int :=
  let known := totalIn ns - unknownIn ns
  globalPops.foldl
    (fun acc p => max acc ((frac (countIn ns p) known - globalProportion p).natAbs : Int)) 0

def maxDeviation (c : Cohort) : Int := maxDevIn (normalised c)

/-- `(1 - max_deviation) * known_fraction`. For a cohort whose ancestry is
entirely in the reference the second factor is 1 and this is exactly the
formula SKILL.md documents; the factor is what stops relabelling a known
sample as unknown from raising the index. -/
def riIn (ns : Counts) : Option Int :=
  let t := totalIn ns
  let u := unknownIn ns
  if t = 0 then none
  else if 2 * u > t then none
  else
    let known := t - u
    some ((2 * max 0 (unit - maxDevIn ns) * (known : Int) + (t : Int)) / (2 * (t : Int)))

def representationIndex (c : Cohort) : Option Int := riIn (normalised c)

/-! ### `compute_heterozygosity_balance` -/

/-- One population's mean heterozygosity, in ten-thousandths; `none` is the
NaN that `compute_heterozygosity` produces for a population with no valid
calls. -/
abbrev Het := Option Int

/-- `mean(measured) / hetDenominator`, and `none` when nothing was measured.
`none` is not zero: zero is the worst possible diversity, which a cohort
nothing is known about has not earned. The Python's `min` is not mirrored
because the Python now refuses any value above `hetDenominator`, so it can
never clamp; the enumerated values here respect that bound. -/
def hetBalance (hs : List Het) : Option Int :=
  let vals := hs.filterMap id
  if vals.isEmpty then none
  else
    let n : Int := vals.length
    let mean := (2 * vals.sum + n) / (2 * n)
    some (unit * mean / hetDenominator)

def unmeasured (hs : List Het) : Nat := (hs.filter Option.isNone).length

/-! ### `compute_fst_coverage` -/

/-- `min(1.0, n_computed / n_possible)`, and `none` when fewer than two
populations leave no pair to compute: coverage of nothing is not zero
coverage. `nPops` is the number of populations that have genotype calls, not
the number of labels, so a pair that could never be computed is not counted
against the run. -/
def fstCoverage (nPops nComputed : Nat) : Option Int :=
  let nPossible := nPops * (nPops - 1) / 2
  if nPossible = 0 then none else some (min unit (frac nComputed nPossible))

/-! ### `compute_geographic_spread` -/

/-- `len(continents) / 7`, over the populations that have samples. -/
def gsIn (ns : Counts) : Int :=
  let reached := continents.filter fun k => ns.any fun x => continentOf x.1 == some k
  (2 * unit * (reached.length : Int) + continentCount) / (2 * continentCount)

def geographicSpread (c : Cohort) : Int := gsIn (normalised c)

/-! ### `compute_heim_score` -/

structure Weights where
  w1 : Nat
  w2 : Nat
  w3 : Nat
  w4 : Nat
  deriving DecidableEq, Repr

def Weights.sum (w : Weights) : Nat := w.w1 + w.w2 + w.w3 + w.w4

/-- How the per-population heterozygosity is laid over a cohort. The real
numbers come from `compute_heterozygosity`, which this model does not cover;
these three patterns are what the rules need to talk about: every population
measured alike, one population with no valid calls, and no valid calls
anywhere. -/
inductive HetPattern where
  | uniform
  | firstNoCall
  | allNoCall
  deriving DecidableEq, Repr

structure Input where
  cohort : Cohort
  pattern : HetPattern
  /-- The mean heterozygosity of a measured population, in ten-thousandths. -/
  het : Int
  /-- How many pairwise FST values came out defined (`n_fst_defined`). -/
  fstComputed : Nat
  weights : Weights
  deriving DecidableEq, Repr

/-- The heterozygosity per population, in the order `normalised` lists them,
which is the order the Python's dict is built in. -/
def hetIn (ns : Counts) (pattern : HetPattern) (het : Int) : List Het :=
  match pattern with
  | HetPattern.uniform => ns.map fun _ => some het
  | HetPattern.allNoCall => ns.map fun _ => none
  | HetPattern.firstNoCall =>
    ns.zipIdx.map fun (_, k) => if k == 0 then none else some het

def hetValues (i : Input) : List Het := hetIn (normalised i.cohort) i.pattern i.het

/-- `n_populations_measured`: the populations with at least one valid call. -/
def measuredIn (ns : Counts) (pattern : HetPattern) (het : Int) : Nat :=
  ns.length - unmeasured (hetIn ns pattern het)

def measuredPops (i : Input) : Nat := measuredIn (normalised i.cohort) i.pattern i.het

structure Components where
  representation : Option Int
  heterozygosity : Option Int
  fst : Option Int
  geographic : Int
  deriving DecidableEq, Repr

def componentsIn (ns : Counts) (pattern : HetPattern) (het : Int)
    (fstComputed : Nat) : Components :=
  { representation := riIn ns
    heterozygosity := hetBalance (hetIn ns pattern het)
    fst := fstCoverage (measuredIn ns pattern het) fstComputed
    geographic := gsIn ns }

def components (i : Input) : Components :=
  componentsIn (normalised i.cohort) i.pattern i.het i.fstComputed

/-- `(w1*ri + w2*hb + w3*fc + w4*gs) * 100`, clamped to 0-100, in hundredths
of a point, and `none` for a cohort with no samples, which
`compute_heim_score` refuses. A component that could not be determined scores
as 0; the Python records the reason beside it. Python normalises the weights
before the sum and this divides after it; the two differ only by float error,
which the conformance test bounds.

This takes an already-normalised cohort. The rules that compare two
scorings of one cohort go through this, so the cohort is normalised once
rather than once per comparison: with `decide` holding every proof term it
builds, the difference is the difference between a proof that finishes and
one that runs a 15 GB machine out of memory. -/
def scoreIn (ns : Counts) (pattern : HetPattern) (het : Int) (fstComputed : Nat)
    (w : Weights) : Option Int :=
  if totalIn ns = 0 then none
  else
    let c := componentsIn ns pattern het fstComputed
    let W : Int := w.sum
    let num :=
      (w.w1 : Int) * c.representation.getD 0
        + (w.w2 : Int) * c.heterozygosity.getD 0
        + (w.w3 : Int) * c.fst.getD 0
        + (w.w4 : Int) * c.geographic
    some (max 0 (min scoreUnit (num / W)))

def heimScore (i : Input) : Option Int :=
  scoreIn (normalised i.cohort) i.pattern i.het i.fstComputed i.weights

def rating (i : Input) : Option Rating := (heimScore i).map ratingOf

/-! ## The input space

The cohorts below are chosen the way `Cnv/Combine.lean` chooses gene counts:
at the boundaries of the step functions and at the corners the rules need to
be able to reach. They are not chosen to make anything pass. -/

/-- A cohort whose shares are as close to `GLOBAL_PROPORTIONS` as integers
allow: OCE is 0.5%, so the total has to be large. -/
def globalMatch : Cohort :=
  [(Pop.afr, 340), (Pop.amr, 260), (Pop.eas, 440), (Pop.eur, 320),
   (Pop.sas, 520), (Pop.oce, 10), (Pop.mid, 120)]

def cohorts : List Cohort :=
  [ []                                              -- no populations at all
  , [(Pop.afr, 0)]                                  -- a label with no samples
  , [(Pop.afr, 0), (Pop.eur, 10)]                   -- one of each
  , [(Pop.afr, 1)]                                  -- one sample
  , [(Pop.afr, 10)]
  , [(Pop.oce, 10)]
  , [(Pop.afrLower, 10)]                            -- the same cohort, lower case
  , [(Pop.afr, 6), (Pop.afrLower, 4)]               -- two spellings, one population
  , [(Pop.other, 10)]                               -- ancestry in no table
  , [(Pop.unknownUpper, 10)]
  , [(Pop.unknownLower, 10)]
  , [(Pop.afr, 10), (Pop.eur, 10)]
  , [(Pop.afrLower, 10), (Pop.eur, 10)]
  , [(Pop.afr, 10), (Pop.eur, 10), (Pop.eas, 10)]
  , [(Pop.afr, 10), (Pop.other, 90)]
  , [(Pop.other, 10), (Pop.unknownLower, 10)]
  , [(Pop.afr, 5), (Pop.unknownUpper, 5)]           -- exactly half unknown
  , [(Pop.afr, 4), (Pop.unknownUpper, 5)]           -- just over half
  , [(Pop.afr, 6), (Pop.unknownLower, 4)]
  , [(Pop.afr, 4), (Pop.unknownLower, 5)]
  , [(Pop.afr, 10), (Pop.amr, 10), (Pop.eas, 10), (Pop.eur, 10),
     (Pop.sas, 10), (Pop.oce, 10), (Pop.mid, 10)]   -- all seven, equally
  , globalMatch
  ]

/-- Heterozygosity values in ten-thousandths: the ends of the range the Python
accepts, which runs to `hetDenominator`, and two values inside it. -/
def hetValuesSpace : List Int := [0, 1250, 2500, 5000]

/-- No pair computed, and more pairs than the largest cohort here has, so the
`min(1.0, ...)` clamp is reached. -/
def fstCounts : List Nat := [0, 3]

/-- The default weights and the two corners that put the whole score on one
component. All three sums are non-zero, which `compute_heim_score` requires:
it raises on a zero sum, so there is nothing to model there. -/
def weightSets : List Weights :=
  [ ⟨35, 25, 20, 20⟩, ⟨100, 0, 0, 0⟩, ⟨0, 0, 0, 100⟩ ]

def patterns : List HetPattern :=
  [HetPattern.uniform, HetPattern.firstNoCall, HetPattern.allNoCall]

def allInputs : List Input :=
  cohorts.flatMap fun c =>
    patterns.flatMap fun pat =>
      hetValuesSpace.flatMap fun h =>
        fstCounts.flatMap fun f =>
          weightSets.map fun w =>
            { cohort := c, pattern := pat, het := h, fstComputed := f, weights := w }

end ClawBio.Equity
