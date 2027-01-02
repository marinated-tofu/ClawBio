import ClawBio.PrsAbstain.Params

/-!
# prs-abstain's `decide`, in Lean

A mirror of `decide` in `skills/prs-abstain/prs_abstain.py`: the function that
turns one individual's marker count and PC coordinates into
`REPORT`, `REFUSE_UNDETERMINABLE` or `REFUSE_DISTANT`, in a fixed gate order.

Only that decision is mirrored. Loading the panel, the PCA projection itself,
`calibrate`, the figures, the three reports and the reproducibility bundle are
outside the model and are covered by the skill's own tests.
`tests/formal/test_prs_abstain_conformance.py` replays every input of the
space below through the real `decide` with a hand-built `Calibration` and
requires the same verdict, cause and reported distance.

## Units, and what is deliberately abstract

`decide` compares a **float** Euclidean distance

    dist = math.dist(individual.pcs[:n], cal.centroid[:n])

against a **float** threshold `cal.mean + cal.k_sd * cal.sd`. Neither has an
exact fixed-unit counterpart: `math.dist` needs a square root and the
threshold a product of two sample statistics, and the kernel reduces neither.
So this model does what `formal/README.md` describes for gwas-prs's
`estimate_percentile`: **the arithmetic that produces the distance and the
threshold is not modelled**. What is modelled is the *comparison* — both
quantities enter as abstract `Int`s in hundredths of a PC unit, so
`dist = 2.50` is `250` and a threshold of `2.50` is `250` — and the order in
which the gates that guard that comparison run.

Concretely, this model says nothing about whether `math.dist` computes the
Euclidean distance correctly, nor about whether `mean + k*sd` is the right
threshold. It says what `decide` does once those two numbers exist, which is
where every rule in `Rules.lean` lives: that marker sufficiency is checked
first, that absent coordinates are never read as the origin, that a
non-finite distance is never inside the threshold, and that the boundary is
inclusive.

The conformance test pins the abstraction to real arithmetic: it builds each
input with a single non-zero PC coordinate, so `math.dist` returns that
coordinate exactly, and asserts that equality before comparing verdicts. If
`math.dist` ever stopped returning it exactly the test fails rather than
quietly testing a different distance.

## Non-finite distances

A `Float` distance can be NaN or infinite — `decide` has a branch for exactly
that — and an `Int` cannot. `PcState.nonFinite` stands for "the coordinates
are present and the distance came out non-finite"; the conformance test
realises it with a coordinate of `inf`, whose `math.dist` is `inf`. The model
therefore covers the branch without pretending `Int` has an infinity.
-/

namespace ClawBio.PrsAbstain

/-- `Decision.verdict`, the three outcomes of `decide`. -/
inductive Verdict where
  | report
  | refuseUndeterminable
  | refuseDistant
  deriving DecidableEq, Repr

/-- `Decision.cause`, the machine-readable reason class. `REPORT` and
`REFUSE_DISTANT` carry no cause in the Python (`cause` defaults to `None`),
which `noCause` stands for. -/
inductive Cause where
  | tooFewMarkers
  | inflatedMarkers
  | noCoordinates
  | distanceNotFinite
  | noCause
  deriving DecidableEq, Repr

/-- What the individual's PC coordinates came to.

`decide` reads them in two steps: `if not individual.pcs` (absent, or an empty
list) and then `if not math.isfinite(dist)`. The distance itself is in
hundredths of a PC unit; see the module header for why it is abstract. -/
inductive PcState where
  /-- `individual.pcs` is `None` or empty: no coordinates at all. -/
  | absent
  /-- Coordinates present, but the distance to the centroid is not finite. -/
  | nonFinite
  /-- Coordinates present, distance `d` hundredths of a PC unit from the centroid. -/
  | at (d : Int)
  deriving DecidableEq, Repr

/-- One run of `decide`: the verdict, the cause and the distance the
`Decision` carries. `distance` is `none` exactly where the Python writes
`distance=None`. -/
structure Outcome where
  verdict : Verdict
  cause : Cause
  distance : Option Int
  deriving DecidableEq, Repr

/-- Gate 1: `if n is None or n < min_markers`. An unknown marker count is
insufficient, not zero. -/
def markersInsufficient (minMarkers : Int) : Option Int → Bool
  | none => true
  | some n => n < minMarkers

/-- Gate 2: `if max_credible_markers is not None and n > max_credible_markers`.
Only reached with a known marker count. -/
def markersInflated : Option Int → Option Int → Bool
  | some n, some cap => n > cap
  | _, _ => false

/-- `decide(individual, cal, min_markers, max_credible_markers)`.

The five gates in the order the Python runs them. Each `return` in the Python
is one branch here, and the fall-through is `REPORT`. -/
def decide (minMarkers : Int) (markers : Option Int) (maxCredible : Option Int)
    (pcs : PcState) (threshold : Int) : Outcome :=
  if markersInsufficient minMarkers markers then
    { verdict := Verdict.refuseUndeterminable, cause := Cause.tooFewMarkers, distance := none }
  else if markersInflated markers maxCredible then
    { verdict := Verdict.refuseUndeterminable, cause := Cause.inflatedMarkers, distance := none }
  else
    match pcs with
    | PcState.absent =>
      { verdict := Verdict.refuseUndeterminable, cause := Cause.noCoordinates, distance := none }
    | PcState.nonFinite =>
      { verdict := Verdict.refuseUndeterminable, cause := Cause.distanceNotFinite, distance := none }
    | PcState.at d =>
      if d > threshold then
        { verdict := Verdict.refuseDistant, cause := Cause.noCause, distance := some d }
      else
        { verdict := Verdict.report, cause := Cause.noCause, distance := some d }

/-- Shorthand for the verdict alone. -/
def verdictOf (minMarkers : Int) (markers maxCredible : Option Int) (pcs : PcState)
    (threshold : Int) : Verdict :=
  (decide minMarkers markers maxCredible pcs threshold).verdict

-- ## The input space

/-- `DEFAULT_MIN_MARKERS` is 30; `minMarkers` is a CLI parameter, so the space
carries the shipped default and one lower value, to keep the rules from
resting on the constant. -/
def minMarkersValues : List Int := [defaultMinMarkers, 5]

/-- Unknown, nothing, either side of the shipped minimum, and a full panel.
`decide` compares `n` against `min_markers` and against
`max_credible_markers` and does nothing else with it, so these cover every
side of both comparisons. -/
def markerValues : List (Option Int) :=
  [none, some 0, some 4, some 5, some (defaultMinMarkers - 1), some defaultMinMarkers,
   some (defaultMinMarkers + 1), some 480]

/-- Absent (the CLI default), a cap below the shipped minimum, and a cap a
real genotype file would give. -/
def maxCredibleValues : List (Option Int) := [none, some 29, some 400, some 480]

/-- Distances in hundredths of a PC unit, against the thresholds below: each
threshold's exact value and one step either side, plus zero and a far
outlier. Zero matters on its own — it is the distance a missing coordinate
would produce if it were read as the origin. -/
def distanceValues : List Int := [0, 99, 100, 101, 249, 250, 251, 1000]

def pcValues : List PcState :=
  PcState.absent :: PcState.nonFinite :: distanceValues.map PcState.at

/-- Two thresholds, so that no rule can rest on one value of
`mean + k_sd * sd`. -/
def thresholdValues : List Int := [100, 250]

abbrev Pred := Int → Option Int → Option Int → PcState → Int → Bool

/-- Quantification over the whole space, as nested `List.all`. -/
def Inputs.all (p : Pred) : Bool :=
  minMarkersValues.all fun mm =>
    markerValues.all fun n =>
      maxCredibleValues.all fun cap =>
        pcValues.all fun pc =>
          thresholdValues.all fun th => p mm n cap pc th

/-- How many inputs `Inputs.all` visits: the same nesting, tallying leaves. -/
def Inputs.count : Nat :=
  minMarkersValues.foldl (init := 0) fun a _ => a +
    markerValues.foldl (init := 0) fun a _ => a +
      maxCredibleValues.foldl (init := 0) fun a _ => a +
        pcValues.foldl (init := 0) fun a _ => a +
          thresholdValues.foldl (init := 0) fun a _ => a + 1

/-- How many inputs satisfy `p`: the non-vacuity count quoted in `Rules.lean`
for each rule's hypothesis. `formal/scripts/export_prs_abstain.py --counts`
prints these. -/
def Inputs.countWhere (p : Pred) : Nat :=
  minMarkersValues.foldl (init := 0) fun a mm => a +
    markerValues.foldl (init := 0) fun a n => a +
      maxCredibleValues.foldl (init := 0) fun a cap => a +
        pcValues.foldl (init := 0) fun a pc => a +
          thresholdValues.foldl (init := 0) fun a th => a + (if p mm n cap pc th then 1 else 0)

/-- One input as a record, for the table emitter in `Table.lean`. -/
structure Input where
  minMarkers : Int
  markers : Option Int
  maxCredible : Option Int
  pcs : PcState
  threshold : Int
  deriving DecidableEq, Repr

def Input.outcome (i : Input) : Outcome :=
  decide i.minMarkers i.markers i.maxCredible i.pcs i.threshold

def allInputs : List Input :=
  minMarkersValues.flatMap fun mm =>
    markerValues.flatMap fun n =>
      maxCredibleValues.flatMap fun cap =>
        pcValues.flatMap fun pc =>
          thresholdValues.map fun th =>
            { minMarkers := mm, markers := n, maxCredible := cap, pcs := pc, threshold := th }

-- Names, for the JSON the conformance test reads. Kept away from anything the
-- proofs touch: Lean's `String` functions do not reduce in the kernel.

def verdictName : Verdict → String
  | Verdict.report => "REPORT"
  | Verdict.refuseUndeterminable => "REFUSE_UNDETERMINABLE"
  | Verdict.refuseDistant => "REFUSE_DISTANT"

def causeName : Cause → String
  | Cause.tooFewMarkers => "too_few_markers"
  | Cause.inflatedMarkers => "inflated_markers"
  | Cause.noCoordinates => "no_coordinates"
  | Cause.distanceNotFinite => "distance_not_finite"
  | Cause.noCause => "null"

end ClawBio.PrsAbstain
