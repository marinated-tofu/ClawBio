import ClawBio.TargetValidation.Rules

/-!
Renders the Lean model's answer for every input of the three
target-validation-scorer spaces, in the exact spelling
`formal/scripts/export_target_validation_scorer.py` writes, and compares it to
the committed file.

    cd formal/lean && lake env lean --run ../scripts/target_validation_scorer_table.lean --check

The Python script is the writer: it derives the thresholds and point values from
the shipped code and restates the scoring independently of both the skill and
this model. This module only checks, so
`formal/target-validation-scorer/expected.generated.json` sits between three
encodings of the same decision — the skill, the export script's restatement and
this model — and any two of them drifting apart fails a check.
-/

namespace ClawBio.TargetValidation

def target : System.FilePath := "../target-validation-scorer/expected.generated.json"

def quoted (s : String) : String := "\"" ++ s ++ "\""

def numJson : Option Int → String
  | none => "null"
  | some n => toString n

def boolJson : Bool → String
  | true => "true"
  | false => "false"

def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun p => quoted p.1 ++ ":" ++ p.2) ++ "}"

def diseaseJson : Option DiseaseEv → String
  | none => "null"
  | some ev => obj [("overall_score_thousandths", numJson ev.assoc)]

def drugJson : Option DrugEv → String
  | none => "null"
  | some ev =>
    obj [("target_class", quoted (className ev.cls)), ("known_ligands", numJson ev.ligands)]

def chemJson : Option ChemEv → String
  | none => "null"
  | some ev =>
    obj [("bioactive_compounds", numJson ev.compounds),
         ("compounds_sub_100nM", numJson ev.potent)]

def clinJson : Option ClinEv → String
  | none => "null"
  | some ev =>
    obj [("max_phase_tenths", numJson ev.phase), ("trials_completed", numJson ev.completed),
         ("trials_active", numJson ev.active)]

def structJson : Option StructEv → String
  | none => "null"
  | some ev =>
    obj [("pdb_structures", numJson ev.pdb),
         ("best_resolution_centi_angstrom", numJson ev.resolution),
         ("co_crystal_ligands", boolJson ev.cocrystal),
         ("alphafold_available", boolJson ev.alphafold)]

def dimEvidenceJson : DimInput → String
  | DimInput.disease ev => diseaseJson ev
  | DimInput.drug ev => drugJson ev
  | DimInput.chem ev => chemJson ev
  | DimInput.clin ev => clinJson ev
  | DimInput.strct ev => structJson ev

def dimensionRows : List String :=
  allDimInputs.map fun d =>
    let s := subOf d
    obj [("space", quoted "dimension"),
         ("dimension", quoted (dimensionOf d)),
         ("evidence", dimEvidenceJson d),
         ("score", numJson s.score),
         ("confidence", quoted (confName s.conf)),
         ("unmeasured", match s.unmeasured with
                        | none => "null"
                        | some f => quoted (fieldName f))]

def evidenceJson (e : Evidence) : String :=
  obj [("disease_association", diseaseJson e.disease),
       ("druggability", drugJson e.drug),
       ("chemical_matter", chemJson e.chem),
       ("clinical_precedent", clinJson e.clin),
       ("structural_data", structJson e.strct)]

/-- The six figures, `null` for each when the input is refused. -/
def resultFields (o : Outcome) : List (String × String) :=
  let pick : (Result → Int) → String := fun f =>
    match o with
    | Outcome.inputError => "null"
    | Outcome.decided r => toString (f r)
  [("raw", pick Result.raw),
   ("penalty", pick Result.penalty),
   ("adjusted", pick Result.adjusted),
   ("dimensions_scored", pick (fun r => (r.scored : Int))),
   ("score_denominator", pick Result.denominator),
   ("decision", match o with
                | Outcome.inputError => "null"
                | Outcome.decided r => quoted (decisionName r.decision))]

def targetRow (e : Evidence) : String :=
  let o := assess e
  obj ([("space", quoted "target"),
        ("evidence", evidenceJson e),
        ("safety_penalties",
          "[" ++ String.intercalate "," (e.safety.map toString) ++ "]"),
        ("outcome", quoted (match o with
                            | Outcome.inputError => "input_error"
                            | Outcome.decided _ => "decided"))] ++ resultFields o)

def rows : List String :=
  dimensionRows ++ allProfiles.map targetRow ++ allPenaltyInputs.map targetRow

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} disagrees with the Lean model: regenerate with \
        python formal/scripts/export_target_validation_scorer.py and rebuild the proofs"
      return 1
    IO.println s!"{target} agrees with the Lean model ({rows.length} rows)"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.TargetValidation
