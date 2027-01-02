import ClawBio.Acmg.Rules

/-!
# The enumerated half of clinical-variant-reporter's rules

`Rules.lean` states the rules; the ones whose hypothesis has to be shown
satisfiable over the real 16,800-input evidence space are checked here, in a
module of their own. One Lean process per module, and `decide +kernel` holds
everything it has evaluated until its declaration is finished, so five of
these in one file was killed for memory on this machine -- the same reason
`Equity`'s rules are spread over four modules. Each builds alone.
-/

namespace ClawBio.Acmg

set_option maxRecDepth 100000
set_option maxHeartbeats 4000000

/-- The same over the enumerated evidence space, so the hypothesis is known to
be satisfiable: 2,400 of the 16,800 inputs fire BA1, and every one of them is
Benign however much pathogenic evidence stands beside it. -/
theorem ba1OverridesEverythingEnumerated :
    Evidence.all (fun e => !ba1 e || classOf e == AcmgClass.benign) = true := by
  decide +kernel

/-- BA1 really does stand alone: there are enumerated inputs where it fires
*against* very strong pathogenic evidence and Benign still wins. Without this
the rule above could be true only because BA1 never coincides with pathogenic
evidence. -/
theorem ba1BeatsPathogenicEvidence :
    Evidence.any (fun e =>
      ba1 e && pvs1 e && classOf e == AcmgClass.benign) = true := by
  decide +kernel

/-- **3b. A conflicting ClinVar record changes the call not at all**: every
enumerated input with a conflicting record classifies exactly as the same
variant with no ClinVar record. 4,200 of the 16,800 inputs carry one. -/
theorem conflictingClinVarChangesNothing :
    Evidence.all (fun e =>
      !clinvarConflicting e.clinvar
        || classOf e == classOf { e with clinvar := ClinVarState.absent }) = true := by
  decide +kernel

/-- **3c. Conflicting interpretations land in Uncertain Significance.** An
otherwise unremarkable variant -- no loss of function, no in-silico support,
a frequency between the PM2 and BS1 cutoffs -- whose only ClinVar record is
conflicting is called Uncertain Significance, not Pathogenic and not Benign.
24 of the 16,800 inputs have exactly that shape. -/
theorem conflictingClinVarAloneIsUncertain :
    Evidence.all (fun e =>
      !(clinvarConflicting e.clinvar
          && e.kind == VariantKind.other
          && e.inSilico == InSilico.absent
          && (e.af == some 100 || e.af == some 10000))
        || classOf e == AcmgClass.uncertain) = true := by
  decide +kernel

/-- **4c. All five classes are reached by the enumerated evidence**, so none
of the five branches is dead code: 2,400 Benign, 978 Likely Benign, 12,504
Uncertain Significance, 783 Likely Pathogenic, 135 Pathogenic. -/
theorem everyClassIsReached :
    [AcmgClass.benign, AcmgClass.likelyBenign, AcmgClass.uncertain,
     AcmgClass.likelyPathogenic, AcmgClass.pathogenic].all
      (fun c => Evidence.any (fun e => classOf e == c)) = true := by
  decide +kernel


end ClawBio.Acmg
