import ClawBio.Nutrigx.Rules

/-!
# Rules nutrigx does not keep

Nothing, as of the fix round. This file held five theorems, each exhibiting an
input on which a rule stated before checking turned out to be violated. All
five were fixed in `skills/nutrigx/`, and each is now a rule proved over the
whole input space in `Rules.lean`:

| Was | Now |
|---|---|
| `AC` at rs1801133 scored as one copy of 677T, normalised to `TG` | `inconsistentGenotypesAreRefused` (rule 16), with `strandConsistentCallsAreScored` (rule 7) as the guard against over-correction |
| One omega-3 SNP out of four reported 10.0/10 Elevated | `aTierMeansTheUntestedSnpsCannotChangeIt` (rule 17), `scoreLiesInsideItsRange`, `fullCoverageIsNeverIndeterminate` |
| The published score's last digit decided by accumulated float error, and by the panel's row order | `scoreIsIndependentOfPanelOrder` (rule 18), `roundingNeverChangesCategory` (rule 9) |
| A domain whose weights did not add up reported `Low` | `scoredDomainsHaveWeight` (rule 19); `validate_panel` refuses NaN, infinite and non-positive weights |
| A VCF `GT 1/1/1` parsed to `TTT`, counted three copies and aborted the run | `nonDiploidCallsAreFailedCalls` (rule 20), `copiesAreDiploid` (rule 6) |

The file is kept rather than deleted so that `ClawBio.lean` still imports it,
and so that the next finding has somewhere to go. A finding belongs here when
the rule is right and the code is wrong, and the fix is a science or reporting
decision rather than a code one.
-/

namespace ClawBio.Nutrigx

end ClawBio.Nutrigx
