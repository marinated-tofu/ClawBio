import ClawBio.PrsAbstain.Gate

/-!
# The prs-abstain input spaces, as JSON

`formal/prs-abstain/expected.generated.json` is written by
`formal/scripts/export_prs_abstain.py`, whose expected outputs are a
transcription of the models in `Decide.lean` and `Gate.lean`. This module
closes that loop: it renders the same file **from the models themselves** and,
with `--check`, fails if a single byte differs.

    cd formal/lean && lake env lean --run ClawBio/PrsAbstain/Table.lean --check
    cd formal/lean && lake env lean --run ClawBio/PrsAbstain/Table.lean

So the chain is

    Lean models  ==(this file)==  expected.generated.json  ==(pytest)==  the skill

and no link can move on its own. Nothing the proofs touch imports this: the
JSON is built with `String` functions, which the kernel does not reduce.
-/

namespace ClawBio.PrsAbstain

def jsonStr (s : String) : String := "\"" ++ s ++ "\""

def jsonBool (b : Bool) : String := if b then "true" else "false"

def jsonList (xs : List String) : String := "[" ++ String.intercalate "," xs ++ "]"

def jsonOptInt : Option Int → String
  | none => "null"
  | some v => toString v

/-- `PcState` as the export script encodes it: `"absent"`, `null` for a
non-finite distance, and the distance in hundredths otherwise. -/
def pcJson : PcState → String
  | PcState.absent => jsonStr "absent"
  | PcState.nonFinite => "null"
  | PcState.at d => toString d

def decideRowJson (i : Input) : String :=
  let o := i.outcome
  jsonList [toString i.minMarkers, jsonOptInt i.markers, jsonOptInt i.maxCredible,
            pcJson i.pcs, toString i.threshold,
            jsonStr (verdictName o.verdict),
            (match o.cause with
             | Cause.noCause => "null"
             | c => jsonStr (causeName c)),
            jsonOptInt o.distance]

def gateRowJson (g : GateInput) : String :=
  jsonList [jsonBool g.applicable, jsonStr (integrityName g.integ),
            jsonStr (verdictName g.verdict), jsonBool g.curated, jsonStr (popName g.pop),
            jsonBool g.released,
            jsonList (g.reasons.map (fun r => jsonStr (withheldName r))),
            toString (caveats g.integ)]

def decideFieldsJson : String :=
  jsonList (["minMarkers", "markers", "maxCredible", "pcs", "threshold",
             "verdict", "cause", "distance"].map jsonStr)

def gateFieldsJson : String :=
  jsonList (["applicable", "integrity", "verdict", "curated", "pop",
             "released", "reasons", "caveats"].map jsonStr)

def tableJson : String := Id.run do
  let mut decideRows : Array String := #[]
  for mm in minMarkersValues do
    for n in markerValues do
      for cap in maxCredibleValues do
        for pc in pcValues do
          for th in thresholdValues do
            decideRows := decideRows.push (decideRowJson
              { minMarkers := mm, markers := n, maxCredible := cap, pcs := pc, threshold := th })
  let mut gateRows : Array String := #[]
  for a in applicableValues do
    for i in integrityValues do
      for v in verdictValues do
        for c in curatedValues do
          for pop in popValues do
            gateRows := gateRows.push (gateRowJson
              { applicable := a, integ := i, verdict := v, curated := c, pop := pop })
  return "{\"decide_fields\":" ++ decideFieldsJson ++ ",\n\"decide_rows\":[\n"
    ++ String.intercalate ",\n" decideRows.toList ++ "],\n"
    ++ "\"gate_fields\":" ++ gateFieldsJson ++ ",\n\"gate_rows\":[\n"
    ++ String.intercalate ",\n" gateRows.toList ++ "]}\n"

def writeTable (path : System.FilePath) (args : List String) : IO UInt32 := do
  let text := tableJson
  if args.contains "--check" then
    let current ← IO.FS.readFile path
    if current != text then
      IO.eprintln s!"{path} does not match the Lean models in ClawBio/PrsAbstain/"
      return 1
    IO.println s!"{path} matches the Lean models"
    return 0
  IO.FS.writeFile path text
  IO.println s!"wrote {path}"
  return 0

end ClawBio.PrsAbstain

def main (args : List String) : IO UInt32 :=
  ClawBio.PrsAbstain.writeTable "../prs-abstain/expected.generated.json" args
