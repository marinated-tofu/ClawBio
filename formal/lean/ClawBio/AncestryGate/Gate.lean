import ClawBio.AncestryGate.Constants

/-!
# The ancestry gating layer, in Lean

A mirror of the part of `skills/ancestry-risk-profiler/` that decides **whether**
an ancestry call may be published and acted on:

* the coverage gate in `infer_ancestry` — fewer than `MIN_AIM_COVERAGE`
  ancestry-informative panel hits and it refuses outright;
* `confidence_band` — the band read off the log-likelihood gap between the top
  two super-populations;
* `_get_risks_with_confidence_gating` — the abstention: a low-confidence call
  whose top posterior is below `LOW_POSTERIOR_ABSTAIN` scores nothing at all.

## What is deliberately outside the model

**The ancestry estimation itself.** The per-marker Hardy-Weinberg likelihood
`q²/2pq/p²`, the `log`, the softmax that turns log-likelihoods into posteriors
and the Wright Fst that decides which panel rows are informative are all floating
point with no exact fixed-unit counterpart, and none of them is a decision — they
are the arithmetic the decision reads. The model takes the log-likelihoods, the
informative-hit count and the top posterior as **given** and proves what the
gating layer does with them. Which markers are informative, and whether 30 of
them is enough, are the owner's scientific calls and are recorded in
`formal/invariants/ancestry-risk-profiler.json`.

## Units, and what the kernel is not being asked to believe

**A log-likelihood is a whole number of hundredths of a unit on `Int`.** Only
differences between log-likelihoods ever reach the band, and the band's
boundaries are documented in whole units (15 and 50), so hundredths represent
every boundary exactly and the comparison `gap > 50` is the same question as
`gapHundredths > 5000`. What the model does not cover is how a log-likelihood is
computed — see above. This is the same split `formal/README.md` describes for
gwas-prs.

**A posterior probability is a whole number of ten-thousandths on `Int`**, which
is exact rather than abstract: the shipped code rounds every posterior to four
decimal places before the abstention reads it.

**The ancestry label is not modelled.** `--ancestry` takes a population and the
gate's answer does not depend on which one, so the override is a `Bool` here; the
validation of the label against `SUPERPOPULATIONS` is the skill's own tests'
business.
-/

namespace ClawBio.AncestryGate

/-! ## The confidence band -/

/-- `confidence_band`'s three answers. -/
inductive Band where
  | high
  | medium
  | low
  deriving DecidableEq, Repr

def allBands : List Band := [Band.high, Band.medium, Band.low]

def bandName : Band → String
  | Band.high => "high"
  | Band.medium => "medium"
  | Band.low => "low"

/-- How much evidence a band claims, so "never weaker" can be stated. -/
def bandRank : Band → Nat
  | Band.low => 0
  | Band.medium => 1
  | Band.high => 2

/-- `confidence_band`, on a gap in hundredths of a log-likelihood unit. The upper
boundary is strict and the lower one is not: a gap of exactly `highGap` is
medium, a gap of exactly `mediumGap` is medium. -/
def band (gap : Int) : Band :=
  if gap > highGap then Band.high
  else if gap ≥ mediumGap then Band.medium
  else Band.low

/-! ## What the gate answers -/

/-- The confidence a published call carries. An override is not a band: it claims
no evidence from the panel at all, so it is its own constructor rather than a
fourth band. -/
inductive Confidence where
  | userSupplied
  | inferred (b : Band)
  deriving DecidableEq, Repr

def confidenceName : Confidence → String
  | Confidence.userSupplied => "user-supplied"
  | Confidence.inferred b => bandName b

/-- What `_get_risks_with_confidence_gating` does next. -/
inductive Scoring where
  | scored
  | scoredWithCaveat
  | abstained
  deriving DecidableEq, Repr

def scoringName : Scoring → String
  | Scoring.scored => "scored"
  | Scoring.scoredWithCaveat => "scored_with_caveat"
  | Scoring.abstained => "abstained"

/-- The whole answer. `refused` is `InsufficientCoverageError`: no ancestry, no
band, no coverage figure and nothing scored. -/
inductive Outcome where
  | refused
  | decided (confidence : Confidence) (scoring : Scoring) (coverage : Nat)
  deriving DecidableEq, Repr

def outcomeName : Outcome → String
  | Outcome.refused => "refused"
  | Outcome.decided _ _ _ => "decided"

/-- The band a published answer carries, or `none` — which is what "a band is
never published below the coverage gate" is a statement about. -/
def publishedBand : Outcome → Option Band
  | Outcome.refused => none
  | Outcome.decided Confidence.userSupplied _ _ => none
  | Outcome.decided (Confidence.inferred b) _ _ => some b

def publishedConfidence : Outcome → Option Confidence
  | Outcome.refused => none
  | Outcome.decided c _ _ => some c

def publishedCoverage : Outcome → Option Nat
  | Outcome.refused => none
  | Outcome.decided _ _ n => some n

def scoringOf : Outcome → Option Scoring
  | Outcome.refused => none
  | Outcome.decided _ s _ => some s

/-- Whether a note rides alongside: the two low-confidence answers carry one and
nothing else does. -/
def carriesNote : Outcome → Bool
  | Outcome.refused => false
  | Outcome.decided _ Scoring.scored _ => false
  | Outcome.decided _ _ _ => true

/-! ## The gate -/

/-- One call on the gating layer: whether `--ancestry` was given, how many
ancestry-informative panel markers matched, the gap between the top two
log-likelihoods in hundredths, and the top posterior in ten-thousandths. -/
structure GateInput where
  override : Bool
  hits : Nat
  gap : Int
  topPosterior : Int
  deriving DecidableEq, Repr

/-- `_get_risks_with_confidence_gating` on a published band and a top posterior:
only the low band consults the posterior at all. -/
def scoringFor (b : Band) (topPosterior : Int) : Scoring :=
  if b == Band.low then
    if topPosterior < abstainBelow then Scoring.abstained else Scoring.scoredWithCaveat
  else Scoring.scored

/-- The gating layer, end to end: `infer_ancestry`'s override branch and coverage
gate, `confidence_band`, then `_get_risks_with_confidence_gating`. -/
def assess (i : GateInput) : Outcome :=
  if i.override then
    Outcome.decided Confidence.userSupplied Scoring.scored 0
  else if i.hits < minCoverage then
    Outcome.refused
  else
    Outcome.decided (Confidence.inferred (band i.gap))
      (scoringFor (band i.gap) i.topPosterior) i.hits

/-! ## The top two of five log-likelihoods

`sorted(log_likelihoods.values(), reverse=True)` and `sorted_ll[0] - sorted_ll[1]`,
as a fold rather than a sort: the kernel reduces a fold over five elements
cheaply and the proofs below only ever need the top two. -/

/-- The largest value of a list; `0` for the empty one, which the five-population
space never reaches. -/
def maxOf (xs : List Int) : Int := xs.foldl (fun a x => if x > a then x else a) (xs.headD 0)

/-- `(sorted_ll[0], sorted_ll[1])`: the largest, and the largest of what is left
once **one** copy of it is taken away, so a tie for the top gives a second equal
to the top rather than to the third value. -/
def topTwo (xs : List Int) : Int × Int :=
  let best := maxOf xs
  (best, maxOf (xs.erase best))

def gapOf (xs : List Int) : Int := (topTwo xs).1 - (topTwo xs).2

/-- The band a set of log-likelihoods earns. -/
def bandOfLikelihoods (xs : List Int) : Band := band (gapOf xs)

/-! ## The input spaces

Two, pinned by `inputCount` and `inputsComplete` in `Rules.lean`. -/

def hitsGrid : List Nat := [0, 1, minCoverage - 1, minCoverage, minCoverage + 1, 100]

def gapGrid : List Int :=
  [0, mediumGap - 1, mediumGap, mediumGap + 1, highGap - 1, highGap, highGap + 1, 20000]

def posteriorGrid : List Int :=
  [0, abstainBelow - 1, abstainBelow, abstainBelow + 1, 10000]

/-- Space 1: every combination of an override, a coverage count either side of
the gate, a gap either side of both band boundaries and a top posterior either
side of the abstention cutoff. -/
def allGateInputs : List GateInput :=
  [false, true].flatMap fun o =>
    hitsGrid.flatMap fun h =>
      gapGrid.flatMap fun g =>
        posteriorGrid.map fun p =>
          { override := o, hits := h, gap := g, topPosterior := p }

/-- The log-likelihood values, in hundredths, the five-population tuples are
built from; chosen so the gap between the top two lands on each side of both band
boundaries and on both boundaries themselves. -/
def llGrid : List Int := [0, -1500, -5000, -5001]

/-- Space 2: every five-population log-likelihood tuple over that grid. -/
def allLikelihoods : List (List Int) :=
  llGrid.flatMap fun a =>
    llGrid.flatMap fun b =>
      llGrid.flatMap fun c =>
        llGrid.flatMap fun d =>
          llGrid.map fun e => [a, b, c, d, e]

end ClawBio.AncestryGate
