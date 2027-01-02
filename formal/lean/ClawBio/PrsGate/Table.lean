import ClawBio.PrsGate.Gates

/-!
# The prs-applicability-gate input space, as JSON

`formal/prs-applicability-gate/expected.generated.json` is written by
`formal/scripts/export_prs_applicability_gate.py`, whose expected outputs are
a transcription of the model in `Gates.lean`. This module closes that loop: it
renders the same file **from the model itself** and, with `--check`, fails if
a single byte differs.

    cd formal/lean && lake env lean --run ClawBio/PrsGate/Table.lean --check
    cd formal/lean && lake env lean --run ClawBio/PrsGate/Table.lean

So the chain is

    Lean model  ==(this file)==  expected.generated.json  ==(pytest)==  the skill

and no link can move on its own: if the transcription in the export script
drifts from the model, `--check` here fails; if the skill drifts from either,
`tests/formal/test_prs_applicability_gate_conformance.py` fails.

The JSON is written by hand rather than with a library, so this pulls in
nothing beyond the model, and the enumeration is a nest of `for` loops rather
than `allInputs.map`: 29,376 rows is more than `List.map` will walk in the
interpreter without overflowing its stack. None of this is reduced by the
kernel — `String` functions do not reduce — and nothing the proofs touch
imports it.
-/

namespace ClawBio.PrsGate

def jsonStr (s : String) : String := "\"" ++ s ++ "\""

def jsonBool (b : Bool) : String := if b then "true" else "false"

def jsonNat (n : Nat) : String := toString n

def jsonList (xs : List String) : String := "[" ++ String.intercalate "," xs ++ "]"

def outcomeChar : Outcome → String
  | Outcome.pass => "P"
  | Outcome.fail => "F"
  | Outcome.notApplicable => "N"

/-- One character per gate outcome, for the conformance table.

The `supported` arm is unreachable: no gate in this model has
`Status.supported` as its effect, which `PrsGate.Rules` proves as
`noGateEverReportsSupported`. It is written out because `Status` is the
shared type and a partial match would not compile. -/
def effectChar : Option Status → String
  | none => "-"
  | some Status.abstain => "A"
  | some Status.rawOnly => "R"
  | some Status.supported => "S"

def rowJson (i : Input) : String :=
  let rows := i.trace
  let fields : List String :=
    [ jsonStr (g2Name i.g2), jsonBool i.g3, jsonStr (g4Name i.g4), jsonStr (g5Name i.g5),
      jsonStr (sexName i.sex), jsonStr (g7Name i.g7), jsonStr (placementName i.placement),
      (match i.placement with
       | Placement.resolved ev _ => jsonStr (evalName ev)
       | _ => "null"),
      (match i.placement with
       | Placement.resolved _ refd => jsonStr (refName refd)
       | _ => "null"),
      jsonStr (statusName i.status),
      (match i.primaryCode with | none => "null" | some c => jsonNat (codeIndex c)),
      (match i.primary with | none => "null" | some r => jsonStr (gateName r.gate)),
      jsonList (i.reasonCodes.map (fun c => jsonNat (codeIndex c))),
      jsonList [jsonBool i.allowed.rawScore, jsonBool i.allowed.standardizedScore,
                jsonBool i.allowed.percentile, jsonBool i.allowed.absoluteRisk],
      jsonStr (String.join (rows.map (fun r => outcomeChar r.outcome))),
      jsonStr (String.join (rows.map (fun r => effectChar r.effect))),
      jsonList (rows.map (fun r => jsonList (r.codes.map (fun c => jsonNat (codeIndex c))))) ]
  jsonList fields

def fieldsJson : String :=
  jsonList (["g2", "g3", "g4", "g5", "sex", "g7", "placement", "eval", "ref",
             "status", "primary_code", "primary_rule", "reason_codes", "allowed",
             "outcomes", "effects", "codes"].map jsonStr)

/-- The code legend, in `REASON_CODES` order, which is what `codeIndex`
indexes into. Listed here rather than derived from `codeIndex` because Lean
has no reflection over a generated inductive's constructors. -/
def codesJson : String :=
  jsonList ([Code.invalidGateInput, Code.unsupportedScoreFormat, Code.scoreFormatUnverified,
             Code.buildUnresolved, Code.alleleHarmonizationFailed, Code.lowScoreability,
             Code.scoreabilityUnverified, Code.palindromicVariantUnresolved,
             Code.variantsMissing, Code.duplicateOrConflictingVariants,
             Code.sexPopulationMismatch, Code.sexNotProvided, Code.sexEvaluationUnverified,
             Code.metadataContradiction, Code.evaluationMetadataUnavailable,
             Code.targetReferenceUnresolved, Code.noRelevantEvaluation,
             Code.evaluationNotInformative, Code.referenceDistributionUnavailable,
             Code.referenceSensitive, Code.referenceSensitivityUnverified].map
              (fun c => jsonStr (codeName c)))

def tableJson : String := Id.run do
  let mut rows : Array String := #[]
  for a in g2Values do
    for b in g3Values do
      for c in g4Values do
        for d in g5Values do
          for e in sexValues do
            for f in g7Values do
              for pl in placementValuesFor (sexKnown e) do
                rows := rows.push (rowJson
                  { g2 := a, g3 := b, g4 := c, g5 := d, sex := e, g7 := f, placement := pl })
  return "{\"fields\":" ++ fieldsJson ++ ",\n\"codes\":" ++ codesJson ++ ",\n\"rows\":[\n"
    ++ String.intercalate ",\n" rows.toList ++ "]}\n"

def writeTable (path : System.FilePath) (args : List String) : IO UInt32 := do
  let text := tableJson
  if args.contains "--check" then
    let current ← IO.FS.readFile path
    if current != text then
      IO.eprintln s!"{path} does not match the Lean model in ClawBio/PrsGate/Gates.lean"
      return 1
    IO.println s!"{path} matches the Lean model"
    return 0
  IO.FS.writeFile path text
  IO.println s!"wrote {path}"
  return 0

end ClawBio.PrsGate

