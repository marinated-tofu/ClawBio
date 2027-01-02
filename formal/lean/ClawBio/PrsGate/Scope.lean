import ClawBio.PrsGate.Gates

/-!
# prs-applicability-gate: which gates may speak at all

The last of six proof modules for this skill; see `Rules.lean` for the
preamble, the input space, and why the proofs are split across files and
stated in curried form.

These are the fail-closed rules about scope: an unresolved reference placement
silences the four gates that would otherwise report on the person's group, a
dependent gate speaks only when its parent passed, an unknown sex is never
read as "the other sex", the trace is always twelve rows in gate order, and an
unusable gate input abstains. Counts in the docstrings come from
`python formal/scripts/export_prs_applicability_gate.py --counts`.
-/

namespace ClawBio.PrsGate

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-! ## 5. Nothing is claimed about an unresolved placement

`_evaluate` computes `resolved` once and, when it is false, writes G9 to G12 as
`not_applicable` without reading their evidence. That is the fail-closed
direction: no evaluation or reference claim is made about a person the gate
could not place. 2,880 of the 29,376 inputs have an unresolved placement and
26,496 a resolved one. -/

def unresolvedWitness : Input := { passingInput with placement := Placement.notClaimed }

def shortPlacementWitness : Input := { passingInput with placement := Placement.claimedButShort }

/-- Both ways a placement can fail are in the space: `INTERMEDIATE`,
`UNSTABLE` or `UNRESOLVED` reported upstream, and a `RESOLVED` status the gate
declines to believe because it rests on too few sites or too low a stability. -/
theorem bothUnresolvedPlacementsAreReachable :
    (Inputs.mem unresolvedWitness && !unresolvedWitness.placement.isResolved
      && Inputs.mem shortPlacementWitness && !shortPlacementWitness.placement.isResolved
      && Inputs.mem passingInput && passingInput.placement.isResolved) = true := by
  decide

theorem anUnresolvedPlacementSilencesTheLaterGates :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      vpl.isResolved
        || ((traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl).drop 8).all (fun r => r.outcome == Outcome.notApplicable)) = true := by
  decide +kernel

/-- An unresolved placement is itself a failure, so the person is never quietly
left without those four gates: G8 fails RAW_ONLY and the status reflects it. -/
theorem anUnresolvedPlacementIsAlwaysAFailure :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      vpl.isResolved
        || ((traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl)[7]?.map (fun r => r.outcome == Outcome.fail) == some true
            && statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl != Status.supported)) = true := by
  decide +kernel

/-- G10 is `not_applicable` unless G9 passed, and G12 unless G11 passed: the
same principle one level down. 14,400 inputs leave G10 `not_applicable` and
9,504 leave G12 `not_applicable`. -/
def g10SilentWitness : Input :=
  { passingInput with placement := Placement.resolved EvalCase.notInformative RefCase.robust }

def g12SilentWitness : Input :=
  { passingInput with
    placement := Placement.resolved EvalCase.informativeSexCovered RefCase.unavailable }

theorem theDependentGatesAreReachablyBothSilentAndSpeaking :
    (Inputs.mem g10SilentWitness
      && g10SilentWitness.trace[9]?.map (fun r => r.outcome) == some Outcome.notApplicable
      && Inputs.mem g12SilentWitness
      && g12SilentWitness.trace[11]?.map (fun r => r.outcome) == some Outcome.notApplicable
      && passingInput.trace[9]?.map (fun r => r.outcome) == some Outcome.pass
      && passingInput.trace[11]?.map (fun r => r.outcome) == some Outcome.pass) = true := by
  decide

theorem aDependentGateSpeaksOnlyWhenItsParentPassed :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      match (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl)[8]?, (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl)[9]?, (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl)[10]?, (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl)[11]? with
      | some g9, some g10, some g11, some g12 =>
        (g9.outcome == Outcome.pass || g10.outcome == Outcome.notApplicable)
          && (g11.outcome == Outcome.pass || g12.outcome == Outcome.notApplicable)
      | _, _, _, _ => false) = true := by
  decide +kernel

/-! ## 5b. An unknown sex is never read as the other sex

G10's `SEX_POPULATION_MISMATCH` says "all the informative evaluations contain
only the other sex", which is a claim about a person whose sex is known. With
no sex on record the gate reports `SEX_EVALUATION_UNVERIFIED` instead, which is
the honest code: the evidence is unknown rather than contrary. 10,368 of the
29,376 inputs have no sex on record, and 3,456 do reach the mismatch code, so
neither side of this rule is empty. -/

def sexUnknownWitness : Input :=
  { passingInput with
    sex := SexCase.notSexSpecificSexUnknown
    placement := Placement.resolved EvalCase.informativeSexUnverified RefCase.robust }

def sexMismatchAtG10Witness : Input :=
  { passingInput with
    placement := Placement.resolved EvalCase.informativeOtherSexOnly RefCase.robust }

theorem bothSidesOfTheSexRuleAreReachable :
    (Inputs.mem sexUnknownWitness && !sexKnown sexUnknownWitness.sex
      && sexUnknownWitness.trace[9]?.map (fun r => r.outcome == Outcome.fail) == some true
      && Inputs.mem sexMismatchAtG10Witness
      && sexMismatchAtG10Witness.trace[9]?.map
          (fun r => r.codes.contains Code.sexPopulationMismatch) == some true) = true := by
  decide

theorem anUnknownSexNeverBecomesASexMismatchAtG10 :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      sexKnown vsex
        || (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl)[9]?.map (fun r => !r.codes.contains Code.sexPopulationMismatch)
            == some true) = true := by
  decide +kernel

/-! ## 6. The trace is twelve rows, in gate order, on every input

`rule_trace` is what a reader audits the decision against, and
`what_would_change_result` is built from it. A missing or reordered row would
misattribute a refusal. -/

theorem theTraceIsTwelveRowsInGateOrder :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl).map (fun r => r.gate) ==
        [Gate.g1, Gate.g2, Gate.g3, Gate.g4, Gate.g5, Gate.g6,
         Gate.g7, Gate.g8, Gate.g9, Gate.g10, Gate.g11, Gate.g12]) = true := by
  decide +kernel

/-- An effect is recorded exactly on the rows that failed: `Trace.add` writes
`effect if outcome == "fail" else None`, so a passing row can never contribute
a severity. -/
theorem onlyFailedRowsCarryAnEffect :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl).all (fun r => (r.outcome == Outcome.fail) == r.effect.isSome)) = true := by
  decide +kernel

/-! ## 7. An unusable gate input abstains, with a code

`evaluate` catches every `TypeError`, `KeyError`, `AttributeError`,
`ValueError`, `IndexError` and `RecursionError` its rules can raise and routes
them to `invalid_input`, which is a single failed G1. This is the gate's floor:
if anything at all goes wrong, nothing may be reported. Stated on the one trace
that path produces rather than over the space, because it short-circuits every
other gate; `tests/formal/test_prs_applicability_gate_conformance.py` exercises
it on five real malformed inputs and on one that raises inside a rule. -/

theorem anInvalidGateInputAbstains :
    (invalidInputTrace.foldl (init := Status.supported) fun acc r =>
      match r.effect with
      | some e => worse acc e
      | none => acc) = Status.abstain := by
  decide

theorem anInvalidGateInputNamesItsCode :
    (invalidInputTrace.find? (fun r => r.outcome == Outcome.fail)).bind (fun r => r.codes.head?)
      = some Code.invalidGateInput := by
  decide

theorem anInvalidGateInputHasNoEmptyCodeList :
    invalidInputTrace.all (fun r => !r.codes.isEmpty) = true := by decide

end ClawBio.PrsGate
