import ClawBio.TargetValidation.Constants

/-!
# Target validation scoring, in Lean

A mirror of the decision layer of
`skills/target-validation-scorer/target_validation_scorer.py`:

* the five dimension scorers (`score_disease_association`, `score_druggability`,
  `score_chemical_matter`, `score_clinical_precedent`, `score_structural_data`),
  each a step function of its evidence fields capped at `DIMENSION_MAX`, with the
  confidence label beside it;
* `_number` and `_unmeasured`, which decide whether a dimension was measured at
  all — a non-finite value is missing evidence, never a scored zero;
* `compute_safety_penalty`, the post-hoc adjustment;
* `coverage_of` and `decide_with_coverage`, which state the denominator the score
  rests on and withhold the tier when a dimension was never measured;
* `decide`, the four-band tier on the adjusted score.

## Units

Every quantity is a whole number of a fixed unit on `Int`:

| Field | Unit |
|---|---|
| `overall_score` | thousandths (0.72 → 720) |
| `max_phase` | tenths (phase 3 → 30) |
| `best_resolution_A` | hundredths of an angstrom (1.8 Å → 180) |
| `known_ligands`, `bioactive_compounds`, `compounds_sub_100nM`, `pdb_structures`, `trials_*` | one count |
| every score, penalty and threshold | one point |

The thresholds and point values come from
`formal/scripts/export_target_validation_scorer.py`, which finds each one by
running the shipped scorer over a grid and reading off where its answer changes.

`Option Int` is a numeric evidence field as `_number` answers for it: `none` is a
**non-finite** measurement (NaN or infinity), which `_number` returns `None` for,
and `some v` is a value — an absent key is written as `some <default>`, since
`_number` substitutes its default before any comparison. `Option <dimension>` is
the dimension itself: `none` is a dimension with no evidence object at all.

## What is outside the model

* `target_class` is matched by lower-cased string membership; the model carries
  an ordinal `absent < other < tractable` and the export script checks that all
  five tractable classes score alike. Letter case and an unlisted class name are
  the shipped code's business.
* A non-number in a numeric field (`InputFieldError` from `_number`) and a
  non-finite penalty. `Int` has no string and no NaN; those refusals rest on the
  skill's own tests.
* `co_crystal_ligands` and `alphafold_available` are read with `ev.get(key,
  False)`, so any truthy value counts. The model carries a `Bool`.
* The rationale sentence, `evidence_trail`, the report, the figure and the
  reproducibility bundle: no scoring decision lives there.
-/

namespace ClawBio.TargetValidation

/-- The confidence label printed beside a sub-score. `_unmeasured` and an absent
dimension both report `low`. -/
inductive Conf where
  | high
  | medium
  | low
  deriving DecidableEq, Repr

def confName : Conf → String
  | Conf.high => "high"
  | Conf.medium => "medium"
  | Conf.low => "low"

/-- The evidence field `_unmeasured` names when a dimension could not be
scored. -/
inductive Field where
  | overallScore
  | knownLigands
  | bioactiveCompounds
  | compoundsSub100nM
  | maxPhase
  | trialsCompleted
  | trialsActive
  | pdbStructures
  | bestResolution
  deriving DecidableEq, Repr

def fieldName : Field → String
  | Field.overallScore => "overall_score"
  | Field.knownLigands => "known_ligands"
  | Field.bioactiveCompounds => "bioactive_compounds"
  | Field.compoundsSub100nM => "compounds_sub_100nM"
  | Field.maxPhase => "max_phase"
  | Field.trialsCompleted => "trials_completed"
  | Field.trialsActive => "trials_active"
  | Field.pdbStructures => "pdb_structures"
  | Field.bestResolution => "best_resolution_A"

/-- One dimension's answer: the score, or `none` when it was not measured, the
confidence label, and the field whose value was missing. `unmeasured` is `none`
both when the dimension was scored and when it had no evidence object at all —
the Python sets the key only in `_unmeasured`. -/
structure Sub where
  score : Option Int
  conf : Conf
  unmeasured : Option Field
  deriving DecidableEq, Repr

/-- A dimension that carries no score at all. -/
def noSub : Sub := ⟨none, Conf.low, none⟩

def missingSub (f : Field) : Sub := ⟨none, Conf.low, some f⟩

/-! ## The five dimension scorers -/

/-- `min(20, s)`: the per-dimension cap. -/
def capped (s : Int) : Int := if s > dimensionMax then dimensionMax else s

structure DiseaseEv where
  /-- `overall_score` in thousandths. -/
  assoc : Option Int
  deriving DecidableEq, Repr

def diseasePoints (raw : Int) : Int :=
  if raw ≥ diseaseHighAt then diseaseHighPoints
  else if raw ≥ diseaseMidAt then diseaseMidPoints
  else 0

def diseaseConf (s : Int) : Conf :=
  if s = diseaseHighPoints then Conf.high
  else if s = diseaseMidPoints then Conf.medium
  else Conf.low

def scoreDisease : Option DiseaseEv → Sub
  | none => noSub
  | some ev =>
    match ev.assoc with
    | none => missingSub Field.overallScore
    | some raw => ⟨some (diseasePoints raw), diseaseConf (diseasePoints raw), none⟩

/-- The target class, as an ordinal: `absent < other < tractable`. -/
inductive TargetClass where
  | absent
  | other
  | tractable
  deriving DecidableEq, Repr

def className : TargetClass → String
  | TargetClass.absent => "absent"
  | TargetClass.other => "other"
  | TargetClass.tractable => "tractable"

def allClasses : List TargetClass :=
  [TargetClass.absent, TargetClass.other, TargetClass.tractable]

def classPoints : TargetClass → Int
  | TargetClass.absent => 0
  | TargetClass.other => classOtherPoints
  | TargetClass.tractable => classTractablePoints

structure DrugEv where
  cls : TargetClass
  ligands : Option Int
  deriving DecidableEq, Repr

def ligandPoints (n : Int) : Int :=
  if n ≥ ligandT3At then ligandT3Points
  else if n ≥ ligandT2At then ligandT2Points
  else if n ≥ ligandT1At then ligandT1Points
  else if n ≥ ligandT0At then ligandT0Points
  else 0

/-- The confidence band druggability and chemical matter share. -/
def countConf (s : Int) : Conf :=
  if s ≥ confHighAt then Conf.high else if s ≥ confMediumAt then Conf.medium else Conf.low

def scoreDrug : Option DrugEv → Sub
  | none => noSub
  | some ev =>
    match ev.ligands with
    | none => missingSub Field.knownLigands
    | some n =>
      let s := capped (classPoints ev.cls + ligandPoints n)
      ⟨some s, countConf s, none⟩

structure ChemEv where
  compounds : Option Int
  potent : Option Int
  deriving DecidableEq, Repr

def compoundPoints (n : Int) : Int :=
  if n ≥ compoundT3At then compoundT3Points
  else if n ≥ compoundT2At then compoundT2Points
  else if n ≥ compoundT1At then compoundT1Points
  else if n ≥ compoundT0At then compoundT0Points
  else 0

def potentPoints (n : Int) : Int :=
  if n ≥ potentT2At then potentT2Points
  else if n ≥ potentT1At then potentT1Points
  else if n ≥ potentT0At then potentT0Points
  else 0

def scoreChem : Option ChemEv → Sub
  | none => noSub
  | some ev =>
    match ev.compounds with
    | none => missingSub Field.bioactiveCompounds
    | some c =>
      match ev.potent with
      | none => missingSub Field.compoundsSub100nM
      | some p =>
        let s := capped (compoundPoints c + potentPoints p)
        ⟨some s, countConf s, none⟩

structure ClinEv where
  /-- `max_phase` in tenths. -/
  phase : Option Int
  completed : Option Int
  active : Option Int
  deriving DecidableEq, Repr

def clinPoints (phase completed active : Int) : Int :=
  if phase ≥ clinPhaseAt then clinPhasePoints
  else if completed > 0 ∨ active > 0 then clinTrialsPoints
  else 0

def clinConf (phase : Int) : Conf :=
  if phase ≥ clinConfHighAt then Conf.high
  else if phase ≥ clinConfMediumAt then Conf.medium
  else Conf.low

def scoreClin : Option ClinEv → Sub
  | none => noSub
  | some ev =>
    match ev.phase with
    | none => missingSub Field.maxPhase
    | some ph =>
      match ev.completed with
      | none => missingSub Field.trialsCompleted
      | some c =>
        match ev.active with
        | none => missingSub Field.trialsActive
        | some a => ⟨some (clinPoints ph c a), clinConf ph, none⟩

structure StructEv where
  pdb : Option Int
  /-- `best_resolution_A` in hundredths of an angstrom; an absent key is
      `some resolutionDefault`. -/
  resolution : Option Int
  cocrystal : Bool
  alphafold : Bool
  deriving DecidableEq, Repr

def structPoints (pdb resolution : Int) (cocrystal alphafold : Bool) : Int :=
  if pdb > 0 ∧ cocrystal = true ∧ resolution < resolutionBelow then structFullPoints
  else if pdb > 0 ∨ alphafold = true then structPartialPoints
  else 0

def structConf (s : Int) : Conf :=
  if s = structFullPoints then Conf.high
  else if s = structPartialPoints then Conf.medium
  else Conf.low

def scoreStruct : Option StructEv → Sub
  | none => noSub
  | some ev =>
    match ev.pdb with
    | none => missingSub Field.pdbStructures
    | some p =>
      match ev.resolution with
      | none => missingSub Field.bestResolution
      | some r =>
        let s := structPoints p r ev.cocrystal ev.alphafold
        ⟨some s, structConf s, none⟩

/-! ## The whole target -/

structure Evidence where
  disease : Option DiseaseEv
  drug : Option DrugEv
  chem : Option ChemEv
  clin : Option ClinEv
  strct : Option StructEv
  /-- One `penalty` per safety signal, in points. -/
  safety : List Int
  deriving DecidableEq, Repr

/-- The five sub-scores, in the order `validate_target` builds them. -/
def subs (e : Evidence) : List Sub :=
  [scoreDisease e.disease, scoreDrug e.drug, scoreChem e.chem, scoreClin e.clin,
    scoreStruct e.strct]

/-- What one dimension adds to the raw score. `validate_target` sums the
sub-scores that are not `None`, so an unmeasured dimension adds nothing — which
is not the same as being scored zero: it is kept out of the denominator too, and
`Rules.lean` is where that distinction is proved. -/
def scoreOr0 (s : Sub) : Int := s.score.getD 0

/-- `sum(v["score"] for v in sub_scores.values() if v["score"] is not None)`,
written as the five terms so that the monotonicity rules see arithmetic rather
than a fold over a filtered list. -/
def rawScore (e : Evidence) : Int :=
  scoreOr0 (scoreDisease e.disease) + scoreOr0 (scoreDrug e.drug) +
    scoreOr0 (scoreChem e.chem) + scoreOr0 (scoreClin e.clin) +
      scoreOr0 (scoreStruct e.strct)

def scoredCount (e : Evidence) : Nat :=
  ((subs e).filter fun s => s.score.isSome).length

/-- `compute_safety_penalty`: the sum of the signals' penalties, or `none` when a
signal carries a positive value. A positive `penalty` is not a penalty, and
summing it raised a 91-point target to 116 — past the top of the scale and into
GO — so it is refused as a named input error rather than guessed at. -/
def penaltyOf : List Int → Option Int
  | [] => some 0
  | p :: rest => if p > 0 then none else (penaltyOf rest).map (p + ·)

inductive Decision where
  /-- `INSUFFICIENT_EVIDENCE`: not a tier and not a negative verdict. -/
  | insufficientEvidence
  | go
  | conditionalGo
  | review
  | noGo
  deriving DecidableEq, Repr

def decisionName : Decision → String
  | Decision.insufficientEvidence => "INSUFFICIENT_EVIDENCE"
  | Decision.go => "GO"
  | Decision.conditionalGo => "CONDITIONAL_GO"
  | Decision.review => "REVIEW"
  | Decision.noGo => "NO_GO"

def allDecisions : List Decision :=
  [Decision.insufficientEvidence, Decision.go, Decision.conditionalGo, Decision.review,
    Decision.noGo]

/-- `decide`: the four bands of the full 100-point scale. -/
def tierOf (adjusted : Int) : Decision :=
  if adjusted ≥ tierGoAt then Decision.go
  else if adjusted ≥ tierConditionalAt then Decision.conditionalGo
  else if adjusted ≥ tierReviewAt then Decision.review
  else Decision.noGo

/-- The figures the report prints, in its own order. -/
structure Result where
  raw : Int
  penalty : Int
  adjusted : Int
  scored : Nat
  denominator : Int
  decision : Decision
  deriving DecidableEq, Repr

inductive Outcome where
  /-- `InputFieldError`, which the CLI turns into exit 2 with the field named. -/
  | inputError
  | decided (r : Result)
  deriving DecidableEq, Repr

def assess (e : Evidence) : Outcome :=
  match penaltyOf e.safety with
  | none => Outcome.inputError
  | some p =>
    let raw := rawScore e
    let adjusted := if raw + p < 0 then 0 else raw + p
    let n := scoredCount e
    Outcome.decided
      { raw := raw, penalty := p, adjusted := adjusted, scored := n,
        denominator := (n : Int) * dimensionMax,
        decision :=
          if (n : Int) < dimensionCount then Decision.insufficientEvidence else tierOf adjusted }

/-! ## The input spaces

Three, pinned by `inputCount` and `inputsComplete` in `Rules.lean`. -/

/-- One dimension's evidence, tagged with which dimension it is. -/
inductive DimInput where
  | disease (ev : Option DiseaseEv)
  | drug (ev : Option DrugEv)
  | chem (ev : Option ChemEv)
  | clin (ev : Option ClinEv)
  | strct (ev : Option StructEv)
  deriving DecidableEq, Repr

def subOf : DimInput → Sub
  | DimInput.disease ev => scoreDisease ev
  | DimInput.drug ev => scoreDrug ev
  | DimInput.chem ev => scoreChem ev
  | DimInput.clin ev => scoreClin ev
  | DimInput.strct ev => scoreStruct ev

def dimensionOf : DimInput → String
  | DimInput.disease _ => "disease_association"
  | DimInput.drug _ => "druggability"
  | DimInput.chem _ => "chemical_matter"
  | DimInput.clin _ => "clinical_precedent"
  | DimInput.strct _ => "structural_data"

/-- `overall_score` in thousandths: each step and one thousandth either side,
plus the ends of the range, plus a non-finite value. -/
def assocGrid : List (Option Int) :=
  [none, some 0, some 399, some 400, some 401, some 699, some 700, some 701, some 1000]

def ligandGrid : List (Option Int) :=
  [none, some 0, some 1, some 10, some 11, some 100, some 101, some 500, some 501]

def compoundGrid : List (Option Int) := ligandGrid

def potentGrid : List (Option Int) :=
  [none, some 0, some 1, some 10, some 11, some 50, some 51]

def phaseGrid : List (Option Int) :=
  [none, some 0, some 5, some 9, some 10, some 11, some 20]

def trialGrid : List (Option Int) := [none, some 0, some 1]

def pdbGrid : List (Option Int) := [none, some 0, some 1]

def resolutionGrid : List (Option Int) :=
  [none, some 0, some 1, some 249, some 250, some 251, some 9900]

def diseaseGrid : List (Option DiseaseEv) :=
  none :: assocGrid.map fun a => some { assoc := a }

def drugGrid : List (Option DrugEv) :=
  none :: allClasses.flatMap fun c => ligandGrid.map fun n => some { cls := c, ligands := n }

def chemGrid : List (Option ChemEv) :=
  none :: compoundGrid.flatMap fun c =>
    potentGrid.map fun p => some { compounds := c, potent := p }

def clinGrid : List (Option ClinEv) :=
  none :: phaseGrid.flatMap fun ph =>
    trialGrid.flatMap fun c =>
      trialGrid.map fun a => some { phase := ph, completed := c, active := a }

def structGrid : List (Option StructEv) :=
  none :: pdbGrid.flatMap fun p =>
    resolutionGrid.flatMap fun r =>
      [false, true].flatMap fun cc =>
        [false, true].map fun af =>
          some { pdb := p, resolution := r, cocrystal := cc, alphafold := af }

/-- Space 1: every dimension's evidence grid, one sub-score per row. -/
def allDimInputs : List DimInput :=
  diseaseGrid.map DimInput.disease ++ drugGrid.map DimInput.drug ++
    chemGrid.map DimInput.chem ++ clinGrid.map DimInput.clin ++
      structGrid.map DimInput.strct

/-! ### The profile space

Five levels per dimension: no evidence object at all, a non-finite deciding
field, a zero score, a middle score, and the highest score that dimension can
reach. -/

def diseaseLevels : List (Option DiseaseEv) :=
  [none, some { assoc := none }, some { assoc := some 0 }, some { assoc := some 400 },
    some { assoc := some 700 }]

def drugLevels : List (Option DrugEv) :=
  [none,
   some { cls := TargetClass.tractable, ligands := none },
   some { cls := TargetClass.absent, ligands := some 0 },
   some { cls := TargetClass.other, ligands := some 11 },
   some { cls := TargetClass.tractable, ligands := some 501 }]

def chemLevels : List (Option ChemEv) :=
  [none,
   some { compounds := none, potent := some 0 },
   some { compounds := some 0, potent := some 0 },
   some { compounds := some 11, potent := some 11 },
   some { compounds := some 501, potent := some 51 }]

def clinLevels : List (Option ClinEv) :=
  [none,
   some { phase := none, completed := some 0, active := some 0 },
   some { phase := some 0, completed := some 0, active := some 0 },
   some { phase := some 0, completed := some 1, active := some 0 },
   some { phase := some 30, completed := some 1, active := some 1 }]

def structLevels : List (Option StructEv) :=
  [none,
   some { pdb := none, resolution := some 180, cocrystal := true, alphafold := true },
   some { pdb := some 0, resolution := some resolutionDefault, cocrystal := false,
          alphafold := false },
   some { pdb := some 1, resolution := some resolutionDefault, cocrystal := false,
          alphafold := false },
   some { pdb := some 1, resolution := some 100, cocrystal := true, alphafold := true }]

/-- Space 2: every combination of the five levels, with no safety signals. -/
def allProfiles : List Evidence :=
  diseaseLevels.flatMap fun a =>
    drugLevels.flatMap fun b =>
      chemLevels.flatMap fun c =>
        clinLevels.flatMap fun d =>
          structLevels.map fun f =>
            { disease := a, drug := b, chem := c, clin := d, strct := f, safety := [] }

/-- Penalty lists. The last two carry a positive value, which is not a penalty
and is refused. -/
def penaltyGrid : List (List Int) :=
  [[], [0], [-10], [-17, 0], [-100], [25], [-5, 3]]

def profileAt (i : Nat) : Evidence :=
  { disease := diseaseLevels[i]!, drug := drugLevels[i]!, chem := chemLevels[i]!,
    clin := clinLevels[i]!, strct := structLevels[i]!, safety := [] }

/-- The three profiles the penalty space is checked over: every dimension at its
highest, every dimension in the middle, and disease association alone — the
audit's TGFBR1 input. -/
def penaltyProfiles : List Evidence :=
  [profileAt 4, profileAt 3,
   { disease := diseaseLevels[4]!, drug := none, chem := none, clin := none,
     strct := none, safety := [] }]

/-- Space 3: each of those against each penalty list. -/
def allPenaltyInputs : List Evidence :=
  penaltyProfiles.flatMap fun e => penaltyGrid.map fun ps => { e with safety := ps }

end ClawBio.TargetValidation
