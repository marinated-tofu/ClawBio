import ClawBio.PrsAbstain.Gate

/-!
# The rules prs-abstain keeps

Every theorem here is checked by Lean's own kernel with plain `decide` over
the whole enumerated space — 1,280 inputs for `decide`, 240 for
`gate_scores`. No `native_decide`, so the compiler is not in the trusted base,
and no `sorry`.

Three things keep that from being hollow:

* `tests/formal/test_prs_abstain_conformance.py` replays every one of those
  1,520 inputs through the real `decide` and `gate_scores` and compares every
  field of the record they return, so the subject of these proofs is the
  shipped behaviour.
* `inputCount`/`inputsComplete` and `gateInputCount`/`gateInputsComplete` pin
  the two spaces to literals, so narrowing a space to make a rule pass breaks
  a theorem in this file first.
* **Every rule of the form "if P then Q" is followed by a theorem counting how
  many inputs satisfy P.** A hypothesis that holds for no input proves
  nothing; the counts are theorems rather than comments so they cannot rot.

Out of scope, and stated here rather than left to be discovered: the
arithmetic behind the distance and the threshold (see `Decide.lean`'s header —
both are abstract `Int`s in hundredths), which traits `check_applicability`
treats as sex-specific, how `integrity_verdict` reaches its verdict, the
`AFShift` caveats, and every rendered sentence. `Float` has no counterpart
here at all: NaN and infinity reach the model only as `PcState.nonFinite`.
-/

namespace ClawBio.PrsAbstain

set_option maxRecDepth 100000

/-! ## The `decide` input space -/

theorem inputCount : Inputs.count = 1280 := by decide

/-- The space is every combination of the listed values. -/
theorem inputsComplete :
    Inputs.count =
      minMarkersValues.length * markerValues.length * maxCredibleValues.length
        * pcValues.length * thresholdValues.length := by
  decide

/-- The enumeration really runs: this is false in exactly one corner of the
space, so the kernel has to reach that corner to refute it. -/
theorem enumerationIsReal :
    Inputs.all (fun mm n cap pc th =>
      !(mm == defaultMinMarkers && n == some 480 && cap == some 480
        && pc == PcState.at 1000 && th == 250)) = false := by
  decide

/-! ## 1. Marker sufficiency is checked before distance, always

The docstring of `decide` opens with "Three outcomes. Marker sufficiency is
checked before distance, always." An individual whose marker count is unknown
or below the minimum is refused as `REFUSE_UNDETERMINABLE` with cause
`too_few_markers`, **whatever their coordinates say** — including coordinates
that would have landed inside the threshold. The distance is never computed,
so the `Decision` carries none. -/

/-- Hypothesis count for the rule below: 640 of 1,280 inputs have an
insufficient marker count. -/
theorem insufficientMarkerInputs :
    Inputs.countWhere (fun mm n _ _ _ => markersInsufficient mm n) = 640 := by decide

theorem markerSufficiencyIsCheckedBeforeDistance :
    Inputs.all (fun mm n cap pc th =>
      !markersInsufficient mm n
        || decide mm n cap pc th ==
            { verdict := Verdict.refuseUndeterminable, cause := Cause.tooFewMarkers,
              distance := none }) = true := by
  decide

/-- The half of that rule which could be vacuous on its own: 288 of the 1,280
inputs have too few markers *and* coordinates that are inside the threshold,
so the marker gate is demonstrably withholding a verdict it could otherwise
have reached. -/
theorem insufficientMarkersWithAnInRangeDistance :
    Inputs.countWhere (fun mm n _ pc th =>
      markersInsufficient mm n && (match pc with | PcState.at d => d ≤ th | _ => false)) = 288 := by
  decide

/-- The second gate, in the same shape: a marker count higher than the number
of calls in the genotype file is not credible and fails closed, before any
coordinate is read. -/
theorem inflatedMarkerInputs :
    Inputs.countWhere (fun mm n cap _ _ =>
      !markersInsufficient mm n && markersInflated n cap) = 160 := by decide

theorem inflatedMarkersFailClosedBeforeDistance :
    Inputs.all (fun mm n cap pc th =>
      !(!markersInsufficient mm n && markersInflated n cap)
        || decide mm n cap pc th ==
            { verdict := Verdict.refuseUndeterminable, cause := Cause.inflatedMarkers,
              distance := none }) = true := by
  decide

/-- 72 of those also have an in-range distance, so the credibility gate too is
withholding a verdict that was otherwise available. -/
theorem inflatedMarkersWithAnInRangeDistance :
    Inputs.countWhere (fun mm n cap pc th =>
      !markersInsufficient mm n && markersInflated n cap
        && (match pc with | PcState.at d => d ≤ th | _ => false)) = 72 := by decide

/-! ## 2. Missing coordinates are never treated as the origin

`decide`'s own words: "Missing coordinates are treated as unplaceable, never
as the origin." The origin is distance 0, which is inside every threshold in
the space, so reading absent coordinates as the origin would `REPORT`. -/

theorem absentCoordinateInputs :
    Inputs.countWhere (fun _ _ _ pc _ => pc == PcState.absent) = 128 := by decide

/-- 48 of those have a sufficient, credible marker count, so the coordinate
gate is the only thing standing between them and a verdict. -/
theorem absentCoordinateInputsReachingTheGate :
    Inputs.countWhere (fun mm n cap pc _ =>
      pc == PcState.absent && !markersInsufficient mm n && !markersInflated n cap) = 48 := by
  decide

theorem missingCoordinatesAreNeverTheOrigin :
    Inputs.all (fun mm n cap pc th =>
      pc != PcState.absent
        || (verdictOf mm n cap pc th == Verdict.refuseUndeterminable
            && (decide mm n cap pc th).distance == none)) = true := by
  decide

/-- The contrast that gives the rule its content: on exactly those inputs, a
distance of 0 — which is what the origin would have produced — does reach
`REPORT`. Without this the rule above would be consistent with a `decide` that
refuses everything. -/
theorem theOriginWouldHaveBeenReported :
    Inputs.all (fun mm n cap pc th =>
      !(pc == PcState.absent && !markersInsufficient mm n && !markersInflated n cap)
        || verdictOf mm n cap (PcState.at 0) th == Verdict.report) = true := by
  decide

/-! ## 3. A non-finite distance is never inside the threshold

`Int` has no NaN, so the model carries "the coordinates are there and
`math.dist` came out non-finite" as its own state. Comparing a NaN against a
threshold in Python is `False` either way, which is exactly the trap: the
`REFUSE_DISTANT` branch would not fire and the fall-through would `REPORT`. -/

theorem nonFiniteDistanceInputs :
    Inputs.countWhere (fun _ _ _ pc _ => pc == PcState.nonFinite) = 128 := by decide

theorem nonFiniteDistanceInputsReachingTheGate :
    Inputs.countWhere (fun mm n cap pc _ =>
      pc == PcState.nonFinite && !markersInsufficient mm n && !markersInflated n cap) = 48 := by
  decide

theorem aNonFiniteDistanceIsNeverInsideTheThreshold :
    Inputs.all (fun mm n cap pc th =>
      pc != PcState.nonFinite
        || (verdictOf mm n cap pc th == Verdict.refuseUndeterminable
            && (decide mm n cap pc th).distance == none)) = true := by
  decide

/-- And on the 48 inputs that reach the finiteness gate — every earlier gate
passed — the cause is the one that names it, rather than a marker refusal
standing in for it. The first statement of this rule asserted that cause for
*every* input with a non-finite distance, which `decide` refuted: an individual
with too few markers is refused for the markers, and the distance is never
computed. The rule was wrong, not the code; this is the corrected form. -/
theorem aNonFiniteDistanceNamesItsOwnGate :
    Inputs.all (fun mm n cap pc th =>
      !(pc == PcState.nonFinite && !markersInsufficient mm n && !markersInflated n cap)
        || (decide mm n cap pc th ==
              { verdict := Verdict.refuseUndeterminable, cause := Cause.distanceNotFinite,
                distance := none })) = true := by
  decide

/-! ## 4. `REPORT` requires a finite distance inside the threshold

The converse direction: nothing reaches `REPORT` except through all four
earlier gates and a distance at or below the threshold. -/

theorem reportingInputs :
    Inputs.countWhere (fun mm n cap pc th => verdictOf mm n cap pc th == Verdict.report) = 216 := by
  decide

theorem reportRequiresADistanceWithinTheThreshold :
    Inputs.all (fun mm n cap pc th =>
      verdictOf mm n cap pc th != Verdict.report
        || (!markersInsufficient mm n && !markersInflated n cap
            && (match pc with | PcState.at d => d ≤ th | _ => false))) = true := by
  decide

/-- The threshold is inclusive: `decide` refuses on `dist > threshold`, so a
distance exactly on it reports. 48 inputs sit exactly on the threshold with
every earlier gate passed. -/
theorem inputsExactlyOnTheThreshold :
    Inputs.countWhere (fun mm n cap pc th =>
      !markersInsufficient mm n && !markersInflated n cap
        && (match pc with | PcState.at d => d == th | _ => false)) = 48 := by decide

theorem theThresholdIsInclusive :
    Inputs.all (fun mm n cap pc th =>
      !(!markersInsufficient mm n && !markersInflated n cap
        && (match pc with | PcState.at d => d == th | _ => false))
        || verdictOf mm n cap pc th == Verdict.report) = true := by
  decide

/-- And one hundredth of a PC unit past it is refused, so the comparison is
not simply never firing. 168 inputs are refused as distant. -/
theorem distantInputs :
    Inputs.countWhere (fun mm n cap pc th =>
      verdictOf mm n cap pc th == Verdict.refuseDistant) = 168 := by decide

theorem oneStepPastTheThresholdIsRefused :
    Inputs.all (fun mm n _cap _ th =>
      !(!markersInsufficient mm n)
        || verdictOf mm n none (PcState.at (th + 1)) th == Verdict.refuseDistant) = true := by
  decide

/-! ## 5. A distance is reported only when it was computed

`Decision.distance` is `None` on every `REFUSE_UNDETERMINABLE` branch and the
rounded distance otherwise. So a reader of the record cannot mistake "no
coordinates" for "at the centroid". -/

theorem inputsCarryingADistance :
    Inputs.countWhere (fun mm n cap pc th =>
      (decide mm n cap pc th).distance.isSome) = 384 := by decide

theorem aDistanceIsReportedOnlyWhenItWasComputed :
    Inputs.all (fun mm n cap pc th =>
      match (decide mm n cap pc th).distance with
      | none => true
      | some d => pc == PcState.at d
                    && !markersInsufficient mm n && !markersInflated n cap) = true := by
  decide

/-- Every `REFUSE_UNDETERMINABLE` names which gate refused, and the two
verdicts that did reach the distance comparison carry no cause — so a cause is
never invented for a decision that was taken on the distance. -/
theorem everyUndeterminableVerdictNamesItsGate :
    Inputs.all (fun mm n cap pc th =>
      let o := decide mm n cap pc th
      match o.verdict with
      | Verdict.refuseUndeterminable => o.cause != Cause.noCause
      | _ => o.cause == Cause.noCause) = true := by
  decide

/-! ## The `gate_scores` input space -/

theorem gateInputCount : GateInputs.count = 240 := by decide

theorem gateInputsComplete :
    GateInputs.count =
      applicableValues.length * integrityValues.length * verdictValues.length
        * curatedValues.length * popValues.length := by
  decide

theorem gateEnumerationIsReal :
    GateInputs.all (fun a i v c pop =>
      !(a == true && i == Integrity.passedClean && v == Verdict.report
        && c == false && pop == PopKind.matching)) = false := by
  decide

/-! ## 6. The percentile is released only when every tier passed

`gate_scores`: "Retain raw scores always; withhold percentile unless every
tier passes." Exactly 3 of the 240 inputs release — applicable, no blocking
integrity reason, `REPORT`, not a curated panel, and a declared reference
population equal to the calibrated one — and the rule says those five
conditions are necessary, not merely sufficient. -/

theorem releasingInputs :
    GateInputs.countWhere (fun a i v c pop => released a i v c pop) = 3 := by decide

theorem releaseRequiresEveryTierToPass :
    GateInputs.all (fun a i v c pop =>
      !released a i v c pop
        || (a && (integrityReasons i).isEmpty && v == Verdict.report
            && !c && pop == PopKind.matching)) = true := by
  decide

/-! ## 7. Each tier, on its own, withholds the percentile

One theorem per tier, each with the count of inputs its hypothesis covers, so
no tier's rule can be carried by another tier's failure. -/

theorem inapplicableInputs :
    GateInputs.countWhere (fun a _ _ _ _ => !a) = 120 := by decide

theorem anInapplicableScoreIsNeverReleased :
    GateInputs.all (fun a i v c pop => a || !released a i v c pop) = true := by decide

theorem failedIntegrityInputs :
    GateInputs.countWhere (fun _ i _ _ _ => i == Integrity.failed) = 48 := by decide

theorem aFailedIntegrityVerdictIsNeverReleased :
    GateInputs.all (fun a i v c pop =>
      i != Integrity.failed || !released a i v c pop) = true := by decide

theorem refusedAncestryInputs :
    GateInputs.countWhere (fun _ _ v _ _ => v != Verdict.report) = 160 := by decide

theorem aRefusedAncestryGateNeverReleasesAPercentile :
    GateInputs.all (fun a i v c pop =>
      v == Verdict.report || !released a i v c pop) = true := by decide

theorem curatedPanelInputs : GateInputs.countWhere (fun _ _ _ c _ => c) = 120 := by decide

/-- A ClawBio curated demonstration panel is never released, whatever label it
carries: its reference distribution is an allele-frequency expectation and not
a cohort. -/
theorem aCuratedPanelIsNeverReleased :
    GateInputs.all (fun a i v c pop => !c || !released a i v c pop) = true := by decide

/-- 3 inputs are a curated panel that passes every *other* tier, which is what
stops the rule above resting on some other failure. -/
theorem curatedPanelsThatPassEveryOtherTier :
    GateInputs.countWhere (fun a i v c pop =>
      c && a && (integrityReasons i).isEmpty && v == Verdict.report
        && pop == PopKind.matching) = 3 := by decide

theorem undeclaredPopulationInputs :
    GateInputs.countWhere (fun _ _ _ _ pop => pop == PopKind.absent) = 60 := by decide

/-- Absent metadata fails closed: a score that declares no reference
population has a percentile of unknown provenance. -/
theorem anUndeclaredReferencePopulationIsNeverReleased :
    GateInputs.all (fun a i v c pop =>
      pop != PopKind.absent || !released a i v c pop) = true := by decide

theorem estimatedReferenceInputs :
    GateInputs.countWhere (fun _ _ _ _ pop => pop == PopKind.estimated) = 60 := by decide

theorem anEstimatedReferenceIsNeverReleased :
    GateInputs.all (fun a i v c pop =>
      pop != PopKind.estimated || !released a i v c pop) = true := by decide

theorem mismatchedReferenceInputs :
    GateInputs.countWhere (fun _ _ _ _ pop => pop == PopKind.other) = 60 := by decide

theorem aReferenceOtherThanTheCalibratedOneIsNeverReleased :
    GateInputs.all (fun a i v c pop =>
      pop != PopKind.other || !released a i v c pop) = true := by decide

/-! ## 8. A missing integrity verdict is never a silent pass

The two absences behave differently and both are recorded. A score whose id is
in none of the supplied scoring files fails closed. A run with no scoring
files at all releases — the tier could not run for any score — but every such
score carries a caveat saying so. -/

theorem unknownIdInputs :
    GateInputs.countWhere (fun _ i _ _ _ => i == Integrity.unknownId) = 48 := by decide

theorem anUninspectableScoreFailsClosed :
    GateInputs.all (fun a i v c pop =>
      i != Integrity.unknownId || !released a i v c pop) = true := by decide

theorem integrityNotSuppliedInputs :
    GateInputs.countWhere (fun _ i _ _ _ => i == Integrity.notSupplied) = 48 := by decide

theorem anUnverifiedIntegrityTierAlwaysCarriesACaveat :
    GateInputs.all (fun _ i _ _ _ =>
      i != Integrity.notSupplied || caveats i ≥ 1) = true := by decide

/-! ## 9. The reasons are in tier order, and the first is the earliest failure

"The first failure decides, and the reason is kept." The reason list is built
tier by tier, so its head is the earliest failing tier and the list never runs
out of order — which is what lets the plain-language report name the actual
cause instead of whichever sentence happened to be appended first. -/

theorem withheldInputs :
    GateInputs.countWhere (fun a i v c pop =>
      !(withheldReasons a i v c pop).isEmpty) = 237 := by decide

/-- 205 of the 240 inputs fail more than one tier, so "in tier order" is a
claim about a list with something in it to order. -/
theorem multiReasonInputs :
    GateInputs.countWhere (fun a i v c pop =>
      (withheldReasons a i v c pop).length ≥ 2) = 205 := by decide

/-- Sorted by `tier`, non-strictly: two reasons can share a tier only if one
rule can raise both, which none can. -/
def sortedByTier : List Withheld → Bool
  | [] => true
  | [_] => true
  | a :: b :: rest => tier a ≤ tier b && sortedByTier (b :: rest)

theorem reasonsAreInTierOrder :
    GateInputs.all (fun a i v c pop =>
      sortedByTier (withheldReasons a i v c pop)) = true := by decide

theorem theFirstReasonIsTheEarliestFailingTier :
    GateInputs.all (fun a i v c pop =>
      match (withheldReasons a i v c pop).head? with
      | none => true
      | some r => (withheldReasons a i v c pop).all (fun s => tier r ≤ tier s)) = true := by
  decide

/-! ## 10. The raw score is retained on every path

The gate withholds a relative statement, never the measurement. -/

theorem theRawScoreIsAlwaysRetained :
    GateInputs.all (fun a i v c pop => rawRetained a i v c pop) = true := by decide

end ClawBio.PrsAbstain
