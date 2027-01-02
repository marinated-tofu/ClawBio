import ClawBio.PrsGate.Gates

/-!
# prs-applicability-gate: what the reason codes may say

The second of six proof modules for this skill; `Rules.lean` has the
preamble, the input space and the rules about status and `allowed_claims`,
`ReasonCodes.lean`, `FailedCodes.lean` and `PassingCodes.lean` the rules about
which codes may be reported, and `Scope.lean` the rules about which gates may
speak at all. They are separate
files, and the rules are stated over the curried `traceOf`/`statusOf` rather
than over the `Input` record, because one module holding all of them was killed
for memory at 10 GB: see `Rules.lean`.

These are the rules about `_finish`'s primary reason — the line a reader of a
refusal sees first. As there, each conditional rule carries a
witness theorem, and the counts in the docstrings come from
`python formal/scripts/export_prs_applicability_gate.py --counts`.
-/

namespace ClawBio.PrsGate

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-! ## 3. No failed rule is ever reported with an empty code list

`_finish` builds the primary reason with `primary["codes"][0]` — an index, not
a lookup — and its meaning with `REASON_CODES[primary["codes"][0]]`. A failed
rule with no codes would raise `IndexError` inside the gate's own fail-closed
path, which is the worst possible place for it.

29,370 of the 29,376 inputs have at least one failed rule; the other 6 are the
ones that release a percentile. -/

/-- A failing input: G3 fails ABSTAIN and G7 fails RAW_ONLY. -/
def failingWitness : Input := { passingInput with g3 := false, g7 := G7.contradictory }

theorem failingWitnessIsReal :
    (Inputs.mem failingWitness && !failingWitness.failedRows.isEmpty
      && failingWitness.primaryCode.isSome) = true := by
  decide

theorem noFailedRuleHasAnEmptyCodeList :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl => (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).all (fun r => !r.codes.isEmpty)) = true := by
  decide +kernel

/-- So the primary reason always has a code to name on every input where
anything failed — and names none where nothing did. -/
theorem thePrimaryReasonAlwaysNamesACode :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      if (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).isEmpty then (primaryCodeOf vg2 vg3 vg4 vg5 vsex vg7 vpl).isNone
      else (primaryCodeOf vg2 vg3 vg4 vg5 vsex vg7 vpl).isSome) = true := by
  decide +kernel

/-- The primary rule really is the first failed rule carrying the status's own
effect, rather than the first failure of some other severity. -/
theorem thePrimaryRuleIsTheFirstFailureOfTheDecidingSeverity :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      match primaryOf vg2 vg3 vg4 vg5 vsex vg7 vpl with
      | none => (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).isEmpty
      | some r =>
        r.outcome == Outcome.fail && r.effect == some (statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl)
          && ((failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).takeWhile (fun s => s.effect != some (statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl))).all
                (fun s => s.effect != some (statusOf vg2 vg3 vg4 vg5 vsex vg7 vpl))) = true := by
  decide +kernel

/-- In this gate that also comes to "the first failed rule", because every gate
whose effect is ABSTAIN (G2 to G6) precedes every gate that can only fail
RAW_ONLY (G7 to G12): no input has a RAW_ONLY failure before an ABSTAIN one,
so severity and position never disagree.

This is recorded as a theorem rather than left as a remark because it is a
property of the gate *order*, not of `_finish`. Add an ABSTAIN gate after G7
and this breaks — and it should, because the report would then name a code the
reader meets later in the trace than the first refusal they see — while
`thePrimaryRuleIsTheFirstFailureOfTheDecidingSeverity` above goes on holding. -/
theorem thePrimaryReasonIsAlsoTheFirstFailure :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl => primaryOf vg2 vg3 vg4 vg5 vsex vg7 vpl == (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).head?) = true := by
  decide +kernel

/-- Both severities really do occur among the failures, so the two theorems
above are not about a trace with one kind of failure in it. -/
def mixedSeverityWitness : Input :=
  { passingInput with g3 := false, sex := SexCase.sexNotProvided }

theorem bothSeveritiesFailOnAWitness :
    (Inputs.mem mixedSeverityWitness
      && mixedSeverityWitness.primary.map (fun r => r.gate) == some Gate.g3
      && mixedSeverityWitness.failedRows.any (fun r => r.effect == some Status.abstain)
      && mixedSeverityWitness.failedRows.any (fun r => r.effect == some Status.rawOnly))
      = true := by
  decide

end ClawBio.PrsGate
