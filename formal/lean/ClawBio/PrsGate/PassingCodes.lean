import ClawBio.PrsGate.Gates

/-!
# prs-applicability-gate: a passing rule's codes stay unreported

One of six proof modules for this skill; `Rules.lean` has the preamble and the
input space, `Order.lean` the rules about the primary reason,
`ReasonCodes.lean`, `FailedCodes.lean` and this file the rules about which
codes reach `reason_codes`, and `Scope.lean` the rules about which gates may
speak at all. They are separate files, and the rules are stated over the
curried `traceOf`/`statusOf` rather than over the `Input` record, because one
module holding all of them was killed for memory at 10 GB: see `Rules.lean`.

The counts in the docstrings come from
`python formal/scripts/export_prs_applicability_gate.py --counts`.
-/

namespace ClawBio.PrsGate

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-! ## 4c. A code carried only by passing rows is never reported

Five gates pass their reason code positionally on both branches — `t.add("G3",
..., "fail" if ... else "pass", ABSTAIN, ["BUILD_UNRESOLVED"], ...)` — so a
*passing* trace row carries a code it did not raise (see `ReasonCodes.lean`).

This file first stated the whole-space theorem

    theorem aPassingRulesCodesNeverReachTheReasonCodes :
        Inputs.all (fun … => (traceOf …).all (fun r =>
          r.outcome != Outcome.pass
            || r.codes.all (fun c =>
                (failedRowsOf …).any (fun s => s.codes.contains c)
                  || !(reasonCodesOf …).contains c))) = true

which is *redundant*: its inner disjunction is exactly what
`ReasonCodes.everyReasonCodeIsCarriedByAFailedRule` already proves of every
code in `reasonCodesOf`, over the same 29,376 inputs. A code carried only by
passing rows is carried by no failed row, so by that theorem it cannot be in
`reasonCodesOf`; the statement above adds nothing and re-derives it per trace
row and per code, which cost 10 GB of kernel memory and was killed (exit 137)
even as the only declaration in its module.

What the whole-space decide did add was the reassurance that the situation is
real rather than vacuous, so that is what this file keeps, as a witness: an
input that *does* report codes, and whose trace still has a passing row
carrying a code that is not among them. 28,656 of the 29,376 inputs have a
passing row carrying a code at all. -/

/-- G3 fails (ABSTAIN, `BUILD_UNRESOLVED`) and G7 fails (RAW_ONLY,
`METADATA_CONTRADICTION`); four further gates pass while carrying
`ALLELE_HARMONIZATION_FAILED`, `LOW_SCOREABILITY`,
`TARGET_REFERENCE_UNRESOLVED` and `REFERENCE_DISTRIBUTION_UNAVAILABLE`, none of
which is reported. -/
def passingCodeWitness : Input :=
  { passingInput with g3 := false, g7 := G7.contradictory }

theorem aPassingRulesCodesAreNotReportedOnAnInputThatDoesReportCodes :
    (Inputs.mem passingCodeWitness
      && !passingCodeWitness.reasonCodes.isEmpty
      && passingCodeWitness.trace.any (fun r =>
          r.outcome == Outcome.pass
            && r.codes.any (fun c => !passingCodeWitness.reasonCodes.contains c))
      && passingCodeWitness.reasonCodes.all (fun c =>
          passingCodeWitness.failedRows.any (fun r => r.codes.contains c))) = true := by
  decide

end ClawBio.PrsGate
