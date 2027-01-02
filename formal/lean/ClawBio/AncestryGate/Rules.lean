import ClawBio.AncestryGate.Gate

/-!
# What the ancestry gating layer is proved to do

Rules about `skills/ancestry-risk-profiler/`'s coverage gate, confidence band and
abstention, over the two spaces `Gate.lean` enumerates:

* `allGateInputs` — 480 inputs: an override or not, against a coverage count
  either side of the gate, a gap either side of both band boundaries and a top
  posterior either side of the abstention cutoff;
* `allLikelihoods` — 1024 five-population log-likelihood tuples over a four-value
  grid in hundredths of a unit.

## How many inputs satisfy each hypothesis

Counted from `formal/ancestry-risk-profiler/expected.generated.json`, which is
the same space. No rule below is vacuous.

| hypothesis | inputs |
| --- | --- |
| no override and fewer hits than the gate (refused) | 120 of 480 |
| a band is published at all | 120 of 480 |
| the published band is low | 30 of 480 |
| low band and a posterior below the cutoff (abstains) | 12 of 480 |
| low band and a posterior at or above it (caveat) | 18 of 480 |
| an override was given | 240 of 480 |
| the top two likelihoods are within `mediumGap` | 539 of 1024 |
| two populations share the top likelihood (a tie) | 534 of 1024 |
| the gap is exactly `mediumGap` | 325 of 1024 |
| the gap is exactly `highGap` | 75 of 1024 |
| the gap is above `highGap` (the only confident tuples) | 5 of 1024 |

The outcome of the 480 gate inputs: 120 refused, 240 user-supplied, 30 high,
60 medium, 30 low; 330 scored, 18 scored with a caveat, 12 abstained.
-/

namespace ClawBio.AncestryGate

set_option maxRecDepth 1000000

/-! ## 0. The space is what it says it is -/

theorem inputCount :
    allGateInputs.length = 2 * 6 * 8 * 5 ∧ allLikelihoods.length = 4 * 4 * 4 * 4 * 4 := by
  decide

theorem inputsComplete :
    allGateInputs.length = 2 * hitsGrid.length * gapGrid.length * posteriorGrid.length ∧
      allLikelihoods.length = llGrid.length ^ 5 := by decide

theorem everyBandIsListed : ∀ b : Band, b ∈ allBands := by
  intro b; cases b <;> decide

theorem everyPopIsListed : ∀ p : Pop, p ∈ allPops := by
  intro p; cases p <;> decide

/-- Every outcome the gate can give is reached by some input, so no rule below is
about a state the shipped code cannot produce. -/
theorem everyOutcomeIsReached :
    (allGateInputs.filter fun i => assess i == Outcome.refused).length = 120 ∧
      (allGateInputs.filter fun i =>
        publishedConfidence (assess i) == some Confidence.userSupplied).length = 240 ∧
        (allGateInputs.filter fun i =>
          publishedBand (assess i) == some Band.high).length = 30 ∧
          (allGateInputs.filter fun i =>
            publishedBand (assess i) == some Band.medium).length = 60 ∧
            (allGateInputs.filter fun i =>
              publishedBand (assess i) == some Band.low).length = 30 ∧
              (allGateInputs.filter fun i =>
                scoringOf (assess i) == some Scoring.abstained).length = 12 ∧
                (allGateInputs.filter fun i =>
                  scoringOf (assess i) == some Scoring.scoredWithCaveat).length = 18 := by
  decide

/-- The enumeration really runs. `allLikelihoods.all` ends in a single `true`
whether it visited 1024 tuples or none of them, so this asserts something that is
false in exactly one corner of the space — the one tuple whose top population
clears the high boundary from the bottom of the grid — and requires the kernel to
reach that corner to refute it. The same device as the other skills' canary
theorems in `formal/README.md`. -/
theorem enumerationIsReal :
    allLikelihoods.all (fun xs => !(xs == [0, -5001, -5001, -5001, -5001])) = false := by
  decide

/-- The shape of a published answer, once the override and the coverage gate are
out of the way. Used by the rules below so none of them has to re-derive it. -/
theorem assessDecided (i : GateInput) (ho : i.override = false) (hh : ¬ i.hits < minCoverage) :
    assess i = Outcome.decided (Confidence.inferred (band i.gap))
      (scoringFor (band i.gap) i.topPosterior) i.hits := by
  simp [assess, ho, hh]

/-! ## 1. A confidence band is never published below the coverage gate

`infer_ancestry` raises `InsufficientCoverageError` before it ever reaches
`confidence_band`, so a file with too few ancestry-informative markers gets no
band at all — not a low one. -/

/-- **Below the gate the answer is a refusal**, whatever the likelihoods say.
120 of the 480 enumerated inputs satisfy the hypothesis. -/
theorem aCallBelowTheGateIsRefused (i : GateInput)
    (ho : i.override = false) (hh : i.hits < minCoverage) : assess i = Outcome.refused := by
  simp [assess, ho, hh]

/-- **And so it publishes no band.** The contrapositive is the rule as the skill
states it: a band reaching a reader means the coverage gate was cleared. 120 of
the 480 enumerated inputs publish a band. -/
theorem noBandIsPublishedBelowTheCoverageGate (i : GateInput) (b : Band)
    (h : publishedBand (assess i) = some b) : minCoverage ≤ i.hits := by
  by_cases ho : i.override = true
  · simp [assess, ho, publishedBand] at h
  · simp only [Bool.not_eq_true] at ho
    by_cases hh : i.hits < minCoverage
    · simp [assess, ho, hh, publishedBand] at h
    · omega

/-- **A high posterior cannot bypass the gate**, which is what the docstring
claims: the most decisive possible evidence, one marker short of the gate, is
still refused. -/
theorem aHighPosteriorCannotBypassTheGate :
    assess { override := false, hits := minCoverage - 1, gap := 20000,
             topPosterior := 10000 } = Outcome.refused := by decide

/-- **More coverage never turns a decision into a refusal.** Holds for every pair
of counts. -/
theorem moreCoverageNeverTurnsADecisionIntoARefusal (i : GateInput) (n : Nat)
    (hn : i.hits ≤ n) (h : assess i ≠ Outcome.refused) :
    assess { i with hits := n } ≠ Outcome.refused := by
  by_cases ho : i.override = true
  · simp [assess, ho]
  · simp only [Bool.not_eq_true] at ho
    by_cases hh : i.hits < minCoverage
    · exact absurd (by simp [assess, ho, hh]) h
    · have : ¬ n < minCoverage := by omega
      simp [assess, ho, this]

/-- **The coverage a published answer reports is the count that was measured**, so
a reader cannot be told the gate was cleared by more markers than matched. -/
theorem theCoverageReportedIsTheCountMeasured (i : GateInput) (ho : i.override = false)
    (hh : ¬ i.hits < minCoverage) : publishedCoverage (assess i) = some i.hits := by
  rw [assessDecided i ho hh]; rfl

/-! ## 2. A gap at exactly a band boundary lands on the documented side

SKILL.md documents low confidence as `LL gap < 15 units`, so 15 itself is medium;
the high boundary is strict, so 50 is medium and only above it is high. The
shipped code used to read `elif gap > 15`, which put a gap of exactly 15 in the
low band — the one value at which the code and its own documentation disagreed.
See `formal/invariants/ancestry-risk-profiler.json` entry 05. -/

/-- **Both boundaries land where SKILL.md says.** One hundredth either side of
each is named too, so the statement pins the boundary rather than a region. -/
theorem theBandBoundariesLandOnTheDocumentedSide :
    band (mediumGap - 1) = Band.low ∧ band mediumGap = Band.medium ∧
      band (highGap - 1) = Band.medium ∧ band highGap = Band.medium ∧
        band (highGap + 1) = Band.high := by decide

/-- **A wider gap is never a less confident band.** Holds for every pair of gaps
on `Int`, not only the enumerated ones. -/
theorem aWiderGapIsNeverALessConfidentBand (g g' : Int) (h : g ≤ g') :
    bandRank (band g) ≤ bandRank (band g') := by
  unfold band
  repeat' split
  all_goals simp [bandRank]
  all_goals omega

/-- **Low is exactly "below the documented gap".** Stated both ways so neither
direction can drift. -/
theorem theLowBandIsExactlyBelowTheGap (g : Int) :
    band g = Band.low ↔ g < mediumGap := by
  unfold band highGap mediumGap
  by_cases h1 : g > 5000 <;> by_cases h2 : g ≥ 1500 <;> simp [h1, h2] <;> omega

/-! ## 3. Two populations within the gap are never one confident call

The gap is the distance between the best population and its nearest rival, so a
rival within `mediumGap` is exactly a gap below `mediumGap`. The fold that finds
the top two is checked against the tuples as well, so "the top two" is not taken
on trust. -/

/-- The fold really does find the largest of the tuple. -/
theorem theTopIsTheMaximum :
    allLikelihoods.all (fun xs => xs.all fun x => decide (x ≤ (topTwo xs).1)) = true := by
  decide

/-- And the second is below it, and is itself one of the populations' values. -/
theorem theSecondIsARivalBelowTheTop :
    allLikelihoods.all (fun xs =>
      decide ((topTwo xs).2 ≤ (topTwo xs).1) && xs.contains (topTwo xs).2) = true := by
  decide

/-- **The gap is between two different populations**: at least two of the five sit
at or above the second value, so it is never the top population measured against
itself. Holds for all 1024 tuples. -/
theorem theGapIsBetweenTwoPopulations :
    allLikelihoods.all (fun xs =>
      decide ((xs.filter fun x => decide ((topTwo xs).2 ≤ x)).length ≥ 2)) = true := by
  decide

/-- **Two populations within the gap are never a confident call.** 539 of the 1024
enumerated tuples satisfy the hypothesis. -/
theorem twoPopulationsWithinTheGapAreNeverConfident (xs : List Int)
    (h : gapOf xs < mediumGap) : bandOfLikelihoods xs = Band.low :=
  (theLowBandIsExactlyBelowTheGap (gapOf xs)).mpr h

/-- **A tie between the top two is never confident**, which is the corner the
abstention exists for: 534 of the 1024 enumerated tuples have two populations at
the same top likelihood, and every one of them is low. -/
theorem aTieBetweenTheTopTwoIsNeverConfident :
    allLikelihoods.all (fun xs =>
      !(decide ((xs.filter fun x => x == (topTwo xs).1).length ≥ 2)) ||
        bandOfLikelihoods xs == Band.low) = true := by
  decide

/-- **And a confident call has a clear top**: the contrapositive, for every tuple
of `Int`. -/
theorem aConfidentCallHasAClearTop (xs : List Int) (h : bandOfLikelihoods xs ≠ Band.low) :
    mediumGap ≤ gapOf xs := by
  unfold bandOfLikelihoods at h
  by_cases hc : gapOf xs < mediumGap
  · exact absurd ((theLowBandIsExactlyBelowTheGap (gapOf xs)).mpr hc) h
  · omega

/-! ## 4. The abstention

`_get_risks_with_confidence_gating`: a low-confidence call whose top posterior is
below `LOW_POSTERIOR_ABSTAIN` scores nothing at all, and says so. -/

/-- **A low-confidence call below the cutoff scores nothing.** 12 of the 480
enumerated inputs satisfy the hypothesis. -/
theorem aLowConfidenceCallBelowTheCutoffScoresNothing (i : GateInput)
    (ho : i.override = false) (hh : ¬ i.hits < minCoverage) (hb : band i.gap = Band.low)
    (hp : i.topPosterior < abstainBelow) :
    scoringOf (assess i) = some Scoring.abstained := by
  simp [assess, ho, hh, hb, scoringOf, scoringFor, hp]

/-- **And at the cutoff it scores, with a caveat**, which is the documented side:
`top_posterior < LOW_POSTERIOR_ABSTAIN` abstains, so the cutoff itself does not.
18 of the 480 enumerated inputs are scored with a caveat. -/
theorem theAbstentionCutoffLandsOnTheDocumentedSide :
    scoringOf (assess { override := false, hits := minCoverage, gap := 0,
                        topPosterior := abstainBelow - 1 }) = some Scoring.abstained ∧
      scoringOf (assess { override := false, hits := minCoverage, gap := 0,
                          topPosterior := abstainBelow }) = some Scoring.scoredWithCaveat := by
  decide

/-- **Nothing but a low-confidence call ever abstains**, so a medium or high call
is never silently dropped. Holds for every input. -/
theorem abstentionHappensOnlyInTheLowBand (i : GateInput)
    (h : scoringOf (assess i) = some Scoring.abstained) :
    publishedBand (assess i) = some Band.low := by
  by_cases ho : i.override = true
  · simp [assess, ho, scoringOf] at h
  · simp only [Bool.not_eq_true] at ho
    by_cases hh : i.hits < minCoverage
    · simp [assess, ho, hh, scoringOf] at h
    · rw [assessDecided i ho hh] at h ⊢
      cases hb : band i.gap <;> simp [hb, scoringFor, scoringOf, publishedBand] at h ⊢

/-- **A higher posterior never abstains where a lower one scored.** Holds for
every pair of posteriors. -/
theorem aHigherPosteriorNeverAbstains (i : GateInput) (p : Int) (hp : i.topPosterior ≤ p)
    (h : scoringOf (assess i) ≠ some Scoring.abstained) :
    scoringOf (assess { i with topPosterior := p }) ≠ some Scoring.abstained := by
  by_cases ho : i.override = true
  · simp [assess, ho, scoringOf]
  · simp only [Bool.not_eq_true] at ho
    by_cases hh : i.hits < minCoverage
    · simp [assess, ho, hh, scoringOf]
    · rw [assessDecided i ho hh] at h
      rw [assessDecided { i with topPosterior := p } ho hh]
      cases hb : band i.gap <;> simp [hb, scoringFor, scoringOf] at h ⊢
      omega

/-- **A caveat rides with every low-confidence answer and with nothing else**, so a
tentative assignment is never reported as a plain one. Holds for every input. -/
theorem aCaveatRidesWithExactlyTheLowConfidenceAnswers :
    allGateInputs.all (fun i =>
      carriesNote (assess i) == (publishedBand (assess i) == some Band.low)) = true := by
  decide

/-! ## 5. An override is not a band

`--ancestry` is a documented ancestry the user supplies. It bypasses the coverage
gate by design, and the skill reports it as `user-supplied` rather than as a
confidence in the panel's own evidence. -/

/-- **An override is never refused and never published as a band**, so no reader
can mistake a supplied ancestry for an inferred one. 240 of the 480 enumerated
inputs are overrides. -/
theorem anOverrideIsNeverABand (i : GateInput) (ho : i.override = true) :
    assess i ≠ Outcome.refused ∧ publishedBand (assess i) = none ∧
      publishedConfidence (assess i) = some Confidence.userSupplied := by
  simp [assess, ho, publishedBand, publishedConfidence]

/-- **And it reports no coverage and scores without a caveat**: it claims no panel
evidence at all, so the coverage figure beside it is zero rather than a count the
gate never checked. -/
theorem anOverrideReportsNoCoverageAndNoCaveat (i : GateInput) (ho : i.override = true) :
    publishedCoverage (assess i) = some 0 ∧ scoringOf (assess i) = some Scoring.scored ∧
      carriesNote (assess i) = false := by
  simp [assess, ho, publishedCoverage, scoringOf, carriesNote]

end ClawBio.AncestryGate
