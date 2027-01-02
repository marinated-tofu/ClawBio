import ClawBio.Acmg.Criteria
import ClawBio.Chunks

/-!
# The rules clinical-variant-reporter keeps

`skills/clinical-variant-reporter/acmg_engine.py` decides what a clinician is
told about a variant: `evaluate_criteria` fires the twelve automatable ACMG
criteria and `classify` turns their tally into one of the five classes of
Richards et al. 2015, Table 5. The rules below are what that machinery must
not get wrong.

The central one is monotonicity, which AGENTS.md asks for on any
"ACMG-style combining rule": *more evidence in one direction never moves the
result the other way*. It is a statement about **two classifications at
once**, so a Hypothesis property can sample it but never settle it. Here both
halves are proved for **every** tally an ACMG curator could ever hand
`classify`, not only the enumerated ones, by abstracting the tally to the
seven Booleans `classify` actually branches on (`tierOf_eq_flags`) and
deciding monotonicity over all 2^10 combinations of those (`flagsPathMono`,
`flagsBenignMono`). That is why adding a 29th criterion, or raising a Table 5
threshold, cannot quietly break the claim.

## Non-vacuity

`formal/README.md` asks that no rule be carried by a hypothesis nothing
satisfies. `inputCount`, `tallyCount` and the two `*Complete` theorems pin the
two enumerated spaces, and
`uv run --no-sync python formal/scripts/export_clinical_variant_reporter.py --counts`
counts the inputs satisfying each conditional rule's hypothesis. At the
committed spaces -- 16,800 evidence inputs and 2,160 tallies -- they are:

| rule | hypothesis | inputs satisfying it |
|---|---|---|
| `ba1OverridesEverythingEnumerated` | BA1 fired | 2,400 of 16,800 evidence inputs |
| `ba1OverridesEverything` | `ba >= 1` | 1,080 of 2,160 tallies |
| `conflictingClinVarChangesNothing` | ClinVar is conflicting | 4,200 of 16,800 |
| `conflictingClinVarSupportsNothing` | ClinVar is conflicting | 4,200 of 16,800 |
| `conflictingClinVarAloneIsUncertain` | conflicting and nothing else | 24 of 16,800 |
| `strongBenignPairIsBenign` | two strong benign criteria | 720 of 2,160 tallies |
| `commonerStepsEnumerated` | a frequency is present, so the step up compares two classifications | 14,400 of 16,800 |
| `singleCriterionStepsEnumerated` | -- | all 2,160 tallies, each stepped at each of seven strengths |
| `everyClassIsReached` | -- | Benign 2,400, Likely Benign 978, Uncertain Significance 12,504, Likely Pathogenic 783, Pathogenic 135 |

A rule whose count is zero would be proving nothing; none here is zero, and
the script fails loudly if one becomes zero.

The enumerated checks themselves live in `Enumerated.lean` and
`Frequency.lean`, one module apiece, because `decide +kernel` holds everything
it has evaluated until its declaration finishes and five of them in this file
was killed for memory on this machine -- the same reason `Equity`'s rules are
spread over four modules.

## Outside the model

`classify` has no floats and no strings, so the mirror is exact. The layer
above it is not modelled: VEP response parsing, `_gnomad_af_for_alt` (the fix
for finding 1 of `formal/audits/clinical-variant-skills.md`), report
rendering, the ACMG SF v3.2 gene list and `self_audit.py`. Finding 1's
corrected *engine* behaviour is pinned by `auditFinding1BrcaStopGained` below
and its allele-keyed frequency lookup by the conformance test; the parser
itself stays the skills' own tests' job.
-/

namespace ClawBio.Acmg

set_option maxRecDepth 100000
set_option maxHeartbeats 4000000
set_option linter.unusedSimpArgs false

/-! ## The enumerated spaces -/

theorem tallyCount : Tally.count = 2160 := by decide

/-- The tally space is every combination of the listed strength counts.
Narrowing it to make a rule pass would have to break this first. -/
theorem talliesComplete :
    Tally.count =
      pvsValues.length * psValues.length * pmValues.length * ppValues.length
        * baValues.length * bsValues.length * bpValues.length := by
  decide

theorem inputCount : Evidence.count = 16800 := by decide

/-- The evidence space is every combination of the listed value sets. -/
theorem inputsComplete :
    Evidence.count =
      afValues.length * kindValues.length * impactValues.length * clinvarValues.length
        * inSilicoValues.length * spliceValues.length := by
  decide

/-! ## The seven flags `classify` branches on

`classify` reads the tally only through seven Booleans. Factoring them out is
what makes the monotonicity rules provable for every tally rather than only
the enumerated ones. -/

def tierFromFlags (baFired bsFired pAny bAny p lp lb : Bool) : Nat :=
  if baFired then 0
  else if bsFired then 0
  else if pAny && bAny then 2
  else if p then 4
  else if lp then 3
  else if lb then 1
  else 2

theorem tierOf_eq_flags (t : Tally) :
    tierOf t = tierFromFlags (decide (1 ≤ t.ba)) (decide (2 ≤ t.bs)) (pathAny t) (benignAny t)
      (pathogenicCombination t) (likelyPathogenicCombination t)
      (likelyBenignCombination t) := by
  unfold tierOf classify tierFromFlags
  by_cases h1 : 1 ≤ t.ba <;> by_cases h2 : 2 ≤ t.bs <;>
    cases hA : pathAny t <;> cases hB : benignAny t <;>
    cases hP : pathogenicCombination t <;> cases hL : likelyPathogenicCombination t <;>
    cases hG : likelyBenignCombination t <;>
    simp [h1, h2, hA, hB, hP, hL, hG, rank]

/-- Monotonicity of the branch table in the pathogenic flags, over all 2^10
combinations. The four `k` hypotheses are the structural facts proved just
below: a Table 5 combination cannot hold with no pathogenic criterion at all,
and a Likely Benign combination cannot hold with no benign criterion. Without
them the claim is **false** -- `p` true with `pAny` false would reach
Pathogenic on a tally that has no pathogenic criterion -- so they are stated
rather than assumed. -/
theorem flagsPathMono :
    ∀ (baFired bsFired bAny lb pAny p lp pAny' p' lp' : Bool),
    (pAny = true → pAny' = true) → (p = true → p' = true) → (lp = true → lp' = true) →
    (p = true → pAny = true) → (lp = true → pAny = true) →
    (p' = true → pAny' = true) → (lp' = true → pAny' = true) →
    (lb = true → bAny = true) →
    tierFromFlags baFired bsFired pAny bAny p lp lb
      ≤ tierFromFlags baFired bsFired pAny' bAny p' lp' lb := by decide

/-- Monotonicity of the branch table in the benign flags, over all 2^11
combinations. -/
theorem flagsBenignMono :
    ∀ (baFired bsFired pAny p lp bAny lb baFired' bsFired' bAny' lb' : Bool),
    (baFired = true → baFired' = true) → (bsFired = true → bsFired' = true) →
    (bAny = true → bAny' = true) → (lb = true → lb' = true) →
    (p = true → pAny = true) → (lp = true → pAny = true) →
    (lb = true → bAny = true) → (lb' = true → bAny' = true) →
    tierFromFlags baFired' bsFired' pAny bAny' p lp lb'
      ≤ tierFromFlags baFired bsFired pAny bAny p lp lb := by decide

/-! ### The structural facts the branch table needs -/

theorem pathogenicCombination_pathAny {t : Tally}
    (h : pathogenicCombination t = true) : pathAny t = true := by
  simp only [pathogenicCombination, pathAny, Bool.or_eq_true, Bool.and_eq_true,
    decide_eq_true_eq] at h ⊢
  omega

theorem likelyPathogenicCombination_pathAny {t : Tally}
    (h : likelyPathogenicCombination t = true) : pathAny t = true := by
  simp only [likelyPathogenicCombination, pathAny, Bool.or_eq_true, Bool.and_eq_true,
    decide_eq_true_eq] at h ⊢
  omega

theorem likelyBenignCombination_benignAny {t : Tally}
    (h : likelyBenignCombination t = true) : benignAny t = true := by
  simp only [likelyBenignCombination, benignAny, Bool.or_eq_true, Bool.and_eq_true,
    decide_eq_true_eq] at h ⊢
  omega

/-! ### The flags are monotone in the tally -/

theorem pathAny_mono {t t' : Tally}
    (h1 : t.pvs ≤ t'.pvs) (h2 : t.ps ≤ t'.ps) (h3 : t.pm ≤ t'.pm) (h4 : t.pp ≤ t'.pp)
    (h : pathAny t = true) : pathAny t' = true := by
  simp only [pathAny, decide_eq_true_eq] at h ⊢; omega

theorem benignAny_mono {t t' : Tally}
    (h1 : t.ba ≤ t'.ba) (h2 : t.bs ≤ t'.bs) (h3 : t.bp ≤ t'.bp)
    (h : benignAny t = true) : benignAny t' = true := by
  simp only [benignAny, decide_eq_true_eq] at h ⊢; omega

theorem pathogenicCombination_mono {t t' : Tally}
    (h1 : t.pvs ≤ t'.pvs) (h2 : t.ps ≤ t'.ps) (h3 : t.pm ≤ t'.pm) (h4 : t.pp ≤ t'.pp)
    (h : pathogenicCombination t = true) : pathogenicCombination t' = true := by
  simp only [pathogenicCombination, Bool.or_eq_true, Bool.and_eq_true,
    decide_eq_true_eq] at h ⊢
  omega

theorem likelyPathogenicCombination_mono {t t' : Tally}
    (h1 : t.pvs ≤ t'.pvs) (h2 : t.ps ≤ t'.ps) (h3 : t.pm ≤ t'.pm) (h4 : t.pp ≤ t'.pp)
    (h : likelyPathogenicCombination t = true) : likelyPathogenicCombination t' = true := by
  simp only [likelyPathogenicCombination, Bool.or_eq_true, Bool.and_eq_true,
    decide_eq_true_eq] at h ⊢
  omega

theorem likelyBenignCombination_mono {t t' : Tally}
    (h2 : t.bs ≤ t'.bs) (h3 : t.bp ≤ t'.bp)
    (h : likelyBenignCombination t = true) : likelyBenignCombination t' = true := by
  simp only [likelyBenignCombination, Bool.or_eq_true, Bool.and_eq_true,
    decide_eq_true_eq] at h ⊢
  omega

/-! ## Rule 1. Monotonicity, both directions, for every tally -/

/-- **1a. Adding a pathogenic criterion never moves the call toward benign.**
The benign tallies are held fixed and each pathogenic strength may only rise;
the class then never falls. Proved for every tally, not only the enumerated
ones. -/
theorem morePathogenicEvidenceNeverWeakens {t t' : Tally}
    (hba : t.ba = t'.ba) (hbs : t.bs = t'.bs) (hbp : t.bp = t'.bp)
    (h1 : t.pvs ≤ t'.pvs) (h2 : t.ps ≤ t'.ps) (h3 : t.pm ≤ t'.pm) (h4 : t.pp ≤ t'.pp) :
    tierOf t ≤ tierOf t' := by
  rw [tierOf_eq_flags, tierOf_eq_flags]
  have hba' : decide (1 ≤ t.ba) = decide (1 ≤ t'.ba) := by rw [hba]
  have hbs' : decide (2 ≤ t.bs) = decide (2 ≤ t'.bs) := by rw [hbs]
  have hbAny : benignAny t = benignAny t' := by simp only [benignAny, hba, hbs, hbp]
  have hlb : likelyBenignCombination t = likelyBenignCombination t' := by
    simp only [likelyBenignCombination, hbs, hbp]
  rw [← hba', ← hbs', ← hbAny, ← hlb]
  exact flagsPathMono _ _ _ _ _ _ _ _ _ _
    (pathAny_mono h1 h2 h3 h4) (pathogenicCombination_mono h1 h2 h3 h4)
    (likelyPathogenicCombination_mono h1 h2 h3 h4)
    pathogenicCombination_pathAny likelyPathogenicCombination_pathAny
    pathogenicCombination_pathAny likelyPathogenicCombination_pathAny
    likelyBenignCombination_benignAny

/-- **1b. Adding a benign criterion never moves the call toward pathogenic.**
The pathogenic tallies are held fixed and each benign strength may only rise;
the class then never rises. Proved for every tally. -/
theorem moreBenignEvidenceNeverStrengthens {t t' : Tally}
    (hpvs : t.pvs = t'.pvs) (hps : t.ps = t'.ps) (hpm : t.pm = t'.pm) (hpp : t.pp = t'.pp)
    (h1 : t.ba ≤ t'.ba) (h2 : t.bs ≤ t'.bs) (h3 : t.bp ≤ t'.bp) :
    tierOf t' ≤ tierOf t := by
  rw [tierOf_eq_flags, tierOf_eq_flags]
  have hpAny : pathAny t = pathAny t' := by
    simp only [pathAny, hpvs, hps, hpm, hpp]
  have hp : pathogenicCombination t = pathogenicCombination t' := by
    simp only [pathogenicCombination, hpvs, hps, hpm, hpp]
  have hlp : likelyPathogenicCombination t = likelyPathogenicCombination t' := by
    simp only [likelyPathogenicCombination, hpvs, hps, hpm, hpp]
  rw [← hpAny, ← hp, ← hlp]
  exact flagsBenignMono _ _ _ _ _ _ _ _ _ _ _
    (by simp only [decide_eq_true_eq]; omega) (by simp only [decide_eq_true_eq]; omega)
    (benignAny_mono h1 h2 h3) (likelyBenignCombination_mono h2 h3)
    (fun h => hpAny ▸ pathogenicCombination_pathAny (hp ▸ h))
    (fun h => hpAny ▸ likelyPathogenicCombination_pathAny (hlp ▸ h))
    likelyBenignCombination_benignAny likelyBenignCombination_benignAny

/-- **1c. The same claim, one criterion at a time, over the enumerated
tallies.** `morePathogenicEvidenceNeverWeakens` is the general statement;
this is the kernel checking the concrete consequence on every tally the twelve
criteria can produce, so the general proof cannot be vacuously about a
`tierOf` that never gets evaluated. -/
theorem singleCriterionStepsEnumerated :
    Tally.all (fun t =>
      tierOf { t with pvs := t.pvs + 1 } ≥ tierOf t
        && tierOf { t with ps := t.ps + 1 } ≥ tierOf t
        && tierOf { t with pm := t.pm + 1 } ≥ tierOf t
        && tierOf { t with pp := t.pp + 1 } ≥ tierOf t
        && tierOf { t with ba := t.ba + 1 } ≤ tierOf t
        && tierOf { t with bs := t.bs + 1 } ≤ tierOf t
        && tierOf { t with bp := t.bp + 1 } ≤ tierOf t) = true := by
  decide

/-! ## Rule 2. BA1 overrides everything beneath it -/

/-- **2. A single stand-alone benign criterion makes the call Benign**,
whatever else fired. Proved for every tally: BA1 is the first branch of
`classify`, and nothing below it can be reached. -/
theorem ba1OverridesEverything (t : Tally) (h : 1 ≤ t.ba) :
    classify t = AcmgClass.benign := by
  simp [classify, h]

/-! ## Rule 3. Conflicting ClinVar interpretations support nothing -/

/-- **3a. A ClinVar record that conflicts fires no ClinVar-backed
criterion.** PS1, PP5 and BP6 all read `supports_pathogenic` /
`supports_benign`, which `ClinVarAssertion` withholds when the record carries
a conflicting token or carries pathogenic-family and benign-family terms at
once. Proved for every `ClinVarState`, not only the enumerated ones. -/
theorem conflictingClinVarSupportsNothing (e : Evidence)
    (h : clinvarConflicting e.clinvar = true) :
    ps1 e = false ∧ pp5 e = false ∧ bp6 e = false := by
  refine ⟨?_, ?_, ?_⟩ <;>
    simp [ps1, pp5, bp6, clinvarSupportsPathogenic, clinvarSupportsBenign, h]

/-! ## Rule 4. Every tally maps to exactly one of the five classes -/

/-- **4a. Nothing falls through the combining rules.** Every tally gets a
class, and `rank` places it in 0-4. -/
theorem everyTallyIsClassified (t : Tally) : rank (classify t) ≤ 4 := by
  unfold classify
  repeat' split
  all_goals simp [rank]

/-- **4b. The fall-through is Uncertain Significance, never silence.** A tally
with no triggered criterion at all is Uncertain Significance. -/
theorem noEvidenceIsUncertain : classify ⟨0, 0, 0, 0, 0, 0, 0⟩ = AcmgClass.uncertain := by
  decide

/-- **4d. Two strong benign criteria are Benign.** Table 5's BS1+BS2 row, and
the only route to Benign that is not BA1. 720 of the 2,160 tallies. -/
theorem strongBenignPairIsBenign (t : Tally) (h : 2 ≤ t.bs) :
    classify t = AcmgClass.benign := by
  by_cases hba : 1 ≤ t.ba <;> simp [classify, h, hba]

/-! ## Rule 6. The regression theorem for audit finding 1 -/

/-- **6. A BRCA1 `stop_gained` at gnomAD AF 4e-06 is Likely Pathogenic.**

Finding 1 of `formal/audits/clinical-variant-skills.md`: this variant came out
`Benign` with codes `BA1,BS1,PVS1` because the frequency of a *different* ALT
allele at the site, 0.12, was read as this variant's. The fix --
`_gnomad_af_for_alt` in `clinical_variant_reporter.py` -- keys the frequency
lookup by the queried ALT. What the engine must then say is pinned here: at
4 millionths PVS1 and PM2 fire, BA1 and BS1 do not, and Table 5's
`pvs ≥ 1 ∧ pm ≥ 1` row gives Likely Pathogenic. The allele-keyed lookup
itself is checked by
`tests/formal/test_clinical_variant_reporter_conformance.py`. -/
theorem auditFinding1BrcaStopGained :
    let e : Evidence :=
      { af := some 4, kind := VariantKind.lof, impact := ImpactLevel.high,
        clinvar := ClinVarState.absent, inSilico := InSilico.absent, splice := none }
    ba1 e = false ∧ bs1 e = false ∧ pvs1 e = true ∧ pm2 e = true
      ∧ classOf e = AcmgClass.likelyPathogenic := by
  refine ⟨rfl, rfl, rfl, rfl, rfl⟩

/-- The same variant with the neighbouring allele's frequency, 0.12, is what
the defect produced: Benign, on BA1 and BS1, with PVS1 still firing. Kept as
a theorem so the difference the fix makes is on the record rather than only in
the audit. -/
theorem auditFinding1BorrowedFrequencyWasBenign :
    let e : Evidence :=
      { af := some 120000, kind := VariantKind.lof, impact := ImpactLevel.high,
        clinvar := ClinVarState.absent, inSilico := InSilico.absent, splice := none }
    ba1 e = true ∧ bs1 e = true ∧ pvs1 e = true
      ∧ classOf e = AcmgClass.benign := by
  refine ⟨rfl, rfl, rfl, rfl⟩

end ClawBio.Acmg
