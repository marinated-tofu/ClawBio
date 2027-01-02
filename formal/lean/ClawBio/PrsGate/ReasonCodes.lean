import ClawBio.PrsGate.Gates

/-!
# prs-applicability-gate: every reported code was raised

One of six proof modules for this skill; `Rules.lean` has the preamble and the
input space, `Order.lean` the rules about the primary reason,
`ReasonCodes.lean`, `FailedCodes.lean` and `PassingCodes.lean` the three rules
about which codes reach `reason_codes`, and `Scope.lean` the rules about which
gates may speak at all. They are separate files, and the rules are stated over
the curried `traceOf`/`statusOf` rather than over the `Input` record, because
one module holding all of them was killed for memory at 10 GB: see
`Rules.lean`. Each of the three code rules peaks at about 10.5 GB on its own
on a 15 GB machine, which is why they are one theorem to a file.

This file: no code reaches `reason_codes` that no failed rule carried.

The counts in the docstrings come from
`python formal/scripts/export_prs_applicability_gate.py --counts`.
-/

namespace ClawBio.PrsGate

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-! ## 4. A code is reported only if a rule that failed carried it

Five gates pass their reason code positionally on both branches — `t.add("G3",
..., "fail" if ... else "pass", ABSTAIN, ["BUILD_UNRESOLVED"], ...)` — so a
*passing* trace row carries a code it did not raise. That is harmless only
because `_finish` reads codes from the failed rules alone, and these are the
theorems that say so. 28,656 of the 29,376 inputs have such a passing row. -/

theorem aPassingRowCarryingACodeIsReachable :
    (Inputs.mem passingInput
      && passingInput.trace.any (fun r => r.outcome == Outcome.pass && !r.codes.isEmpty)
      && passingInput.reasonCodes.isEmpty) = true := by
  decide

theorem everyReasonCodeIsCarriedByAFailedRule :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      (reasonCodesOf vg2 vg3 vg4 vg5 vsex vg7 vpl).all (fun c => (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).any (fun r => r.codes.contains c))) = true := by
  decide +kernel

end ClawBio.PrsGate
