import ClawBio.Equity.Constants

/-!
# The HEIM Equity Score, in Lean

A mirror of the scoring and threshold layer of
`skills/equity-scorer/equity_scorer.py`: `compute_representation_index`,
`compute_heterozygosity_balance`, `compute_fst_coverage`,
`compute_geographic_spread` and the composite in `compute_heim_score`,
including the clamp and the rating bands.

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

Two things cannot be modelled on `Int` at all: NaN and infinity. A
heterozygosity of NaN is modelled as a missing value (`none`), which is what
the Python's `np.isnan` filter treats it as, but a heterozygosity of `inf`,
and a mean of `[inf, -inf]`, have no integer counterpart. Those live in
`skills/equity-scorer/tests/test_equity_properties.py` as Hypothesis
properties against the real Python instead, and finding 4 in
`Findings.lean` records what they turned up.
-/

namespace ClawBio.Equity

/-- A cohort as `pop_counts`: a label and how many samples carry it. Python's
`pop_counts` is a dict, so a label appears at most once; `allInputs` only
builds cohorts with distinct labels. -/
abbrev Cohort := List (Pop × Nat)

def cohortTotal (c : Cohort) : Nat := (c.map Prod.snd).sum

def countOf (c : Cohort) (p : Pop) : Nat :=
  ((c.filter fun x => x.1 == p).map Prod.snd).sum

/-- `v / total` in ten-thousandths, rounded to nearest rather than truncated,
so the model never drifts more than half a unit from Python's float. -/
def frac (v t : Nat) : Int :=
  if t = 0 then 0 else ((2 * unit * (v : Int) + (t : Int)) / (2 * (t : Int)))

/-! ### `compute_representation_index`

`None` is the function's own "unreliable, do not use" answer, and
`compute_heim_score` scores it as 0. -/

/-- The fraction of samples whose label is exactly the string `"UNKNOWN"`.
Python reads `pop_counts.get("UNKNOWN", 0)`, so only that one spelling is
counted; `Findings.lean` records what follows from that. -/
def unknownCount (c : Cohort) : Nat := countOf c Pop.unknownUpper

/-- `unknown_fraction > 0.5`, compared exactly rather than through `frac`, so
the guard's boundary is not decided by a rounding. -/
def unknownUnreliable (c : Cohort) : Bool :=
  2 * unknownCount c > cohortTotal c

/-- `max_deviation`: the largest gap between this cohort's share of a global
population and that population's global share. Only the seven keys of
`GLOBAL_PROPORTIONS` are looked at. -/
def maxDeviation (c : Cohort) : Int :=
  let t := cohortTotal c
  globalPops.foldl
    (fun acc p => max acc ((frac (countOf c p) t - globalProportion p).natAbs : Int)) 0

def representationIndex (c : Cohort) : Option Int :=
  if cohortTotal c = 0 then none
  else if unknownUnreliable c then none
  else some (max 0 (unit - maxDeviation c))

/-! ### `compute_heterozygosity_balance` -/

/-- One population's mean heterozygosity, in ten-thousandths; `none` is the
NaN that `compute_heterozygosity` produces for a population with no valid
calls. -/
abbrev Het := Option Int

/-- `min(1.0, mean(non-NaN values) / 0.5)`, with `0.0` when every value is
NaN. Note what is *not* here: no lower clamp, and no upper clamp before the
mean, both faithful to the Python. -/
def hetBalance (hs : List Het) : Int :=
  let vals := hs.filterMap id
  if vals.isEmpty then 0
  else
    let n : Int := vals.length
    -- mean, rounded to nearest; the values in `allInputs` are non-negative, so
    -- `Int`'s truncation towards zero never bites.
    let mean := (2 * vals.sum + n) / (2 * n)
    min unit (unit * mean / hetDenominator)

/-! ### `compute_fst_coverage` -/

/-- `min(1.0, n_computed / n_possible)`, with `0.0` when no pair is possible.
`n_populations` is `len(pop_counts)`, so a population listed with zero samples
still enlarges the denominator. -/
def fstCoverage (nPops nComputed : Nat) : Int :=
  let nPossible := nPops * (nPops - 1) / 2
  if nPossible = 0 then 0 else min unit (frac nComputed nPossible)

/-! ### `compute_geographic_spread` -/

/-- `len(continents) / 7`. Python is handed `set(pop_counts.keys())`, so a
label counts whatever its sample count is, zero included. -/
def geographicSpread (c : Cohort) : Int :=
  let reached := continents.filter fun k => c.any fun x => continentOf x.1 == some k
  (2 * unit * (reached.length : Int) + continentCount) / (2 * continentCount)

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

def hetValues (i : Input) : List Het :=
  match i.pattern with
  | HetPattern.uniform => i.cohort.map fun _ => some i.het
  | HetPattern.allNoCall => i.cohort.map fun _ => none
  | HetPattern.firstNoCall =>
    i.cohort.zipIdx.map fun (_, k) => if k == 0 then none else some i.het

structure Components where
  representation : Option Int
  heterozygosity : Int
  fst : Int
  geographic : Int
  deriving DecidableEq, Repr

def components (i : Input) : Components :=
  { representation := representationIndex i.cohort
    heterozygosity := hetBalance (hetValues i)
    fst := fstCoverage i.cohort.length i.fstComputed
    geographic := geographicSpread i.cohort }

/-- `(w1*ri + w2*hb + w3*fc + w4*gs) * 100`, clamped to 0-100, in hundredths
of a point. Python normalises the weights before the sum and this divides
after it; the two differ only by float error, which the conformance test
bounds. An `ri` of `None` scores as 0, as `ri_for_score` does. -/
def heimScore (i : Input) : Int :=
  let c := components i
  let W : Int := i.weights.sum
  let num :=
    (i.weights.w1 : Int) * c.representation.getD 0
      + (i.weights.w2 : Int) * c.heterozygosity
      + (i.weights.w3 : Int) * c.fst
      + (i.weights.w4 : Int) * c.geographic
  max 0 (min scoreUnit (num / W))

def rating (i : Input) : Rating := ratingOf (heimScore i)

/-! ## The input space

`compute_heim_score` takes a cohort, a heterozygosity per population, a count
of defined FST pairs and four weights. The cohorts below are chosen the way
`Cnv/Combine.lean` chooses gene counts: at the boundaries of the step
functions and at the corners the rules need to be able to reach. They are not
chosen to make anything pass. -/

/-- A cohort whose shares are as close to `GLOBAL_PROPORTIONS` as integers
allow: OCE is 0.5%, so the total has to be large. -/
def globalMatch : Cohort :=
  [(Pop.afr, 340), (Pop.amr, 260), (Pop.eas, 440), (Pop.eur, 320),
   (Pop.sas, 520), (Pop.oce, 10), (Pop.mid, 120)]

def cohorts : List Cohort :=
  [ []                                              -- no populations at all
  , [(Pop.afr, 0)]                                  -- a label with no samples
  , [(Pop.afr, 1)]                                  -- one sample
  , [(Pop.afr, 10)]
  , [(Pop.oce, 10)]
  , [(Pop.afrLower, 10)]                            -- the same cohort, lower case
  , [(Pop.other, 10)]                               -- ancestry in no table
  , [(Pop.unknownUpper, 10)]
  , [(Pop.unknownLower, 10)]
  , [(Pop.afr, 10), (Pop.eur, 10)]
  , [(Pop.afrLower, 10), (Pop.eur, 10)]
  , [(Pop.afr, 10), (Pop.eur, 10), (Pop.eas, 10)]
  , [(Pop.afr, 10), (Pop.other, 90)]
  , [(Pop.other, 10), (Pop.unknownLower, 10)]
  , [(Pop.afr, 5), (Pop.unknownUpper, 5)]           -- exactly half UNKNOWN
  , [(Pop.afr, 4), (Pop.unknownUpper, 5)]           -- just over half
  , [(Pop.afr, 5), (Pop.unknownLower, 5)]
  , [(Pop.afr, 4), (Pop.unknownLower, 5)]
  , [(Pop.afr, 10), (Pop.amr, 10), (Pop.eas, 10), (Pop.eur, 10),
     (Pop.sas, 10), (Pop.oce, 10), (Pop.mid, 10)]   -- all seven, equally
  , globalMatch
  ]

/-- Heterozygosity values in ten-thousandths: the ends of the range, the
saturation point of `min(1.0, mean/0.5)`, and one value below it. -/
def hetValuesSpace : List Int := [0, 2500, 5000, 10000]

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
