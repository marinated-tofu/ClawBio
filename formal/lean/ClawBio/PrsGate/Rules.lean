import ClawBio.PrsGate.Gates

/-!
# The rules prs-applicability-gate keeps

Every theorem here is checked by Lean's own kernel over the whole enumerated
space of 29,376 gate inputs. No `native_decide`, so the compiler stays out of
the trusted base, and no `sorry`.

The rules are spread over six modules — this one, `Order.lean`,
`ReasonCodes.lean`, `FailedCodes.lean`, `PassingCodes.lean` and `Scope.lean` —
because one module holding all of them was killed for memory at 10 GB:
`decide` keeps what it evaluated until the declaration ends, and a process per
module gives that memory back. Each builds on its own. The three rules about
reason codes each peak near 10.5 GB by themselves on a 15 GB machine, which is
why they are one theorem to a file.

Three more things about the form of these proofs were forced rather than
chosen, and each one cost a build killed for memory before it was:

* The rules are stated over the **curried** `traceOf`/`statusOf` rather than
  over the `Input` record, because the kernel reduces a field projection off a
  structure it has just built far more slowly than it passes an argument — the
  same finding `ClawBio/SampleQc/Triage.lean` records.
* The space is quantified as `Inputs.all`, seven nested `List.all`, not as a
  materialised list: 29,376 elements is more than the kernel will walk without
  overflowing its C stack, which is also why nothing here is stated about
  `allInputs.length`.
* `decide +kernel` skips the elaborator's own duplicate evaluation. The check
  that counts is still the kernel's.

A trace of twelve rows, each with its own code list, is simply a heavier thing
to evaluate 29,376 times than the integer comparisons the other skills' models
reduce to.

What keeps the result from being hollow:

* `tests/formal/test_prs_applicability_gate_conformance.py` builds a real gate
  input for every one of those 29,376 inputs, runs the shipped `evaluate`
  against the shipped `config/calibration.yaml`, and compares the status, the
  primary reason, the reason codes, all four `allowed_claims` entries and all
  twelve trace rows' outcome, effect and codes. So these proofs are about the
  shipped behaviour and not a convenient idealisation.
* `inputCount`, `inputsComplete` and `placementCaseCount` pin the space to
  literals, and `enumerationIsReal` refutes a claim that is false in exactly
  one corner of it, so narrowing the space to make a rule pass breaks a theorem
  here first.
* **No rule's hypothesis is empty.** Each conditional rule carries a witness
  theorem exhibiting an input of the space that satisfies it, and the docstring
  states how many of the 29,376 inputs do. Those counts come from
  `python formal/scripts/export_prs_applicability_gate.py --counts`, which
  reaches them through its own transcription of this model rather than through
  the model itself.

The rules across the three modules are about order and fail-closed behaviour,
which is what the gate's own comments claim: that the worst effect decides
rather than the last one and that `allowed_claims.percentile` needs every gate
(both here), that `_finish`'s `primary["codes"][0]` can never index an empty
list (`Order.lean`), and that the evaluation and reference gates cannot speak
without a resolved placement (`Scope.lean`).

Out of scope, and not implied by anything below: whether each gate *reads its
evidence correctly*. `Gates.lean` abstracts every gate to the outcomes its own
comparisons can reach; the comparisons themselves, the detail sentences, the
evidence ledger and the digest are covered by the skill's own tests.
-/

namespace ClawBio.PrsGate

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-! ## The input space -/

theorem inputCount : Inputs.count = 29376 := by decide +kernel

/-- The space is every combination of the five gates that stand alone with
every reachable (sex, placement) pair. The placement factor is not constant: a
person whose sex is unknown has four evaluation outcomes rather than five,
because G10 cannot find "only the other sex" without a sex to compare. -/
theorem inputsComplete :
    Inputs.count =
      g2Values.length * g3Values.length * g4Values.length * g5Values.length * g7Values.length
        * ((sexValues.filter (fun s => sexKnown s)).length * (placementValuesFor true).length
           + (sexValues.filter (fun s => !sexKnown s)).length
             * (placementValuesFor false).length) := by
  decide +kernel

/-- The placement cases are the two unresolved ones plus every
evaluation-by-reference combination a resolved placement can reach; G10 and
G12 are determined by G9 and G11, which is why they are not separate factors. -/
theorem placementCaseCount :
    (placementValuesFor true).length = 2 + (evalValuesFor true).length * refValues.length
      ∧ (placementValuesFor false).length
          = 2 + (evalValuesFor false).length * refValues.length
      ∧ (placementValuesFor true).length = 22
      ∧ (placementValuesFor false).length = 18 := by
  decide +kernel

/-- The enumeration really runs. `Inputs.all` ends in a single `true` whether
it visited 29,376 inputs or none of them, so this asserts something that is
false in exactly one corner of the space — every gate at its first enumerated
state — and requires the kernel to reach that corner to refute it. The same
device as the other skills' canary theorems in `formal/README.md`. -/
theorem enumerationIsReal :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      !(vg2 == G2.additive && vg3 == true && vg4 == G4.noneLocated && vg5 == G5.unverified
        && vsex == SexCase.notSexSpecificSexKnown && vg7 == G7.resolved
        && vpl == Placement.notClaimed)) = false := by
  decide +kernel

/-! ## 1. The worst effect decides, and a passing gate never overrides a failure

`_finish` takes the maximum severity over the *failed* rules. The two ways to
get this wrong are to let the last rule win and to let a later pass clear an
earlier failure, and both are ruled out below.

28,896 of the 29,376 inputs have a failing ABSTAIN gate; 28,360 of those have a
gate that passes *after* it, and 28,518 have a RAW_ONLY failure alongside the
ABSTAIN one, so the maximum is taken over a set with both severities in it. -/

/-- A failing ABSTAIN gate (G3), with gates that pass both before and after it,
and a RAW_ONLY failure (G7) beside it. -/
def abstainFailureWitness : Input := { passingInput with g3 := false, g7 := G7.contradictory }

theorem abstainFailureWitnessIsReal :
    (Inputs.mem abstainFailureWitness
      && abstainFailureWitness.failedRows.any (fun r => r.effect == some Status.abstain)
      && abstainFailureWitness.failedRows.any (fun r => r.effect == some Status.rawOnly)
      && (abstainFailureWitness.trace.drop 3).any (fun r => r.outcome == Outcome.pass)
      && (abstainFailureWitness.trace.take 2).any (fun r => r.outcome == Outcome.pass))
      = true := by
  decide

/-- **A failing ABSTAIN gate can never be overridden.** -/
theorem aFailingAbstainGateIsNeverOverridden :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      !((failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).any (fun r => r.effect == some Status.abstain))
        || statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl == Status.abstain) = true := by
  decide +kernel

/-- The converse half, so the rule above is not "everything abstains": 474 of
the 29,376 inputs fail only RAW_ONLY gates, and every one of them comes out
RAW_ONLY. -/
def rawOnlyFailureWitness : Input := { passingInput with g7 := G7.contradictory }

theorem rawOnlyFailureWitnessIsReal :
    (Inputs.mem rawOnlyFailureWitness
      && !rawOnlyFailureWitness.failedRows.isEmpty
      && !(rawOnlyFailureWitness.failedRows.any (fun r => r.effect == some Status.abstain))
      && rawOnlyFailureWitness.status == Status.rawOnly) = true := by
  decide

theorem onlyRawOnlyFailuresGiveRawOnly :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      !(!(failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).isEmpty
        && !((failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).any (fun r => r.effect == some Status.abstain)))
        || statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl == Status.rawOnly) = true := by
  decide +kernel

/-- And the status is exactly the worst failed effect, never a later or an
earlier one: no failed effect is worse than the status, and the status is
carried by some failed rule unless nothing failed. -/
theorem statusIsTheWorstFailedEffect :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).all (fun r =>
          match r.effect with
          | some e => severity e ≤ severity (statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl)
          | none => true)
        && (statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl == Status.supported
            || (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).any (fun r => r.effect == some (statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl)))) = true := by
  decide +kernel

/-! ## 2. `allowed_claims.percentile` needs every gate

`allowed_claims` is derived from the status alone, so the claim worth proving
is that the status it needs — `SUPPORTED` — requires every one of the twelve
gates to have passed or been inapplicable. Exactly 6 of the 29,376 inputs
release a percentile and 29,370 withhold it; 480 allow the raw score. -/

theorem aPercentileIsReachable :
    (Inputs.mem passingInput && passingInput.allowed.percentile
      && passingInput.failedRows.isEmpty) = true := by
  decide

theorem aWithheldPercentileIsReachable :
    (Inputs.mem abstainFailureWitness && !abstainFailureWitness.allowed.percentile) = true := by
  decide

theorem thePercentileNeedsEveryGate :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      !(allowedOf vg2 vg3 vg4 vg5 vsex vg7 vpl).percentile
        || ((failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).isEmpty
            && (traceOf vg2 vg3 vg4 vg5 vsex vg7 vpl).all (fun r => r.outcome != Outcome.fail))) = true := by
  decide +kernel

/-- A standardised score travels with the percentile, and the raw score is
allowed exactly when the gate did not abstain. `absolute_risk` is false on
every input: the gate never converts a score into absolute risk. -/
theorem allowedClaimsFollowTheStatus :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      (allowedOf vg2 vg3 vg4 vg5 vsex vg7 vpl).standardizedScore == ((allowedOf vg2 vg3 vg4 vg5 vsex vg7 vpl).percentile)
        && (allowedOf vg2 vg3 vg4 vg5 vsex vg7 vpl).rawScore == (statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl != Status.abstain)
        && (allowedOf vg2 vg3 vg4 vg5 vsex vg7 vpl).absoluteRisk == false) = true := by
  decide +kernel

/-- Both sides of that `==` occur, so it is not an equality between two
constants: `rawOnlyFailureWitness` allows the raw score without the
percentile, and `abstainFailureWitness` allows neither. -/
theorem bothSidesOfTheRawScoreRuleOccur :
    (rawOnlyFailureWitness.allowed.rawScore
      && !rawOnlyFailureWitness.allowed.percentile
      && !abstainFailureWitness.allowed.rawScore) = true := by
  decide

/-- No gate ever carries `SUPPORTED` as its effect.

`SUPPORTED` is the status when nothing failed, so it is not something a failed
rule can ask for: every failed row's effect is `ABSTAIN` or `RAW_ONLY`. The
renderer in `Table.lean` still writes the `supported` arm out, because `Status`
is the shared type and a partial match would not compile; this says that arm is
never reached. -/
theorem noGateEverReportsSupported :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).all (fun r =>
        r.effect != some Status.supported)) = true := by
  decide +kernel

end ClawBio.PrsGate
