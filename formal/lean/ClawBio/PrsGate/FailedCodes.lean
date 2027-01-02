import ClawBio.PrsGate.Gates

/-!
# prs-applicability-gate: every raised code is reported

One of six proof modules for this skill; `Rules.lean` has the preamble and the
input space, `Order.lean` the rules about the primary reason,
`ReasonCodes.lean`, `FailedCodes.lean` and `PassingCodes.lean` the three rules
about which codes reach `reason_codes`, and `Scope.lean` the rules about which
gates may speak at all. They are separate files, and the rules are stated over
the curried `traceOf`/`statusOf` rather than over the `Input` record, because
one module holding all of them was killed for memory at 10 GB: see
`Rules.lean`. Each of the three code rules peaks at about 10.5 GB on its own
on a 15 GB machine, which is why they are one theorem to a file.

This file: the direction that would hide a refusal — every code a failed
rule carries is reported.

The counts in the docstrings come from
`python formal/scripts/export_prs_applicability_gate.py --counts`.
-/

namespace ClawBio.PrsGate

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-! ## 4b. A failed rule's codes always reach `reason_codes`

See `ReasonCodes.lean` for the other direction and for why the passing rows of
this trace carry codes at all. -/

/-- The other direction, which is the one that would hide a refusal: every code
a failed rule carries is in `reason_codes`. -/
theorem everyFailedRulesCodesAreReported :
    Inputs.all (fun vg2 vg3 vg4 vg5 vsex vg7 vpl =>
      (failedRowsOf vg2 vg3 vg4 vg5 vsex vg7 vpl).all (fun r => r.codes.all (fun c => (reasonCodesOf vg2 vg3 vg4 vg5 vsex vg7 vpl).contains c))) = true := by
  decide +kernel

end ClawBio.PrsGate
