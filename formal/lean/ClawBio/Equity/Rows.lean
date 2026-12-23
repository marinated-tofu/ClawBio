import ClawBio.Equity.Score

/-!
# The input space, written out for the conformance test

`formal/equity/expected.generated.json` holds one row per input in
`allInputs`, with what this model answers for it.
`tests/formal/test_equity_conformance.py` replays every row through the real
`compute_heim_score` and requires the Python's floats to agree with these
integers to within half a unit of their scale.

Nothing in `Rules.lean` or `Findings.lean` imports this module: the strings
live here so that the kernel never has to reduce one. There is no `lake exe`
for it, because `Tables.lean` belongs to the other two skills; run

    lake env lean --run ../scripts/equity_rows.lean
-/

namespace ClawBio.Equity

def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

def str (s : String) : String := "\"" ++ esc s ++ "\""

def patternName : HetPattern → String
  | HetPattern.uniform => "uniform"
  | HetPattern.firstNoCall => "first_no_call"
  | HetPattern.allNoCall => "all_no_call"

def cohortJson (c : Cohort) : String :=
  "[" ++ String.intercalate ","
    (c.map fun x => "[" ++ str (popName x.1) ++ "," ++ toString x.2 ++ "]") ++ "]"

def optJson : Option Int → String
  | none => "null"
  | some v => toString v

def hetJson (hs : List Het) : String :=
  "[" ++ String.intercalate ","
    (hs.map fun h => match h with | none => "null" | some v => toString v) ++ "]"

def rowJson (i : Input) : String :=
  let c := components i
  "{" ++ String.intercalate "," [
    "\"cohort\":" ++ cohortJson i.cohort,
    "\"pattern\":" ++ str (patternName i.pattern),
    "\"het\":" ++ hetJson (hetValues i),
    "\"fstComputed\":" ++ toString i.fstComputed,
    "\"weights\":[" ++ String.intercalate ","
      [toString i.weights.w1, toString i.weights.w2,
       toString i.weights.w3, toString i.weights.w4] ++ "]",
    "\"representationIndex\":" ++ optJson c.representation,
    "\"heterozygosityBalance\":" ++ optJson c.heterozygosity,
    "\"fstCoverage\":" ++ optJson c.fst,
    "\"geographicSpread\":" ++ toString c.geographic,
    "\"populations\":" ++ toString (normalised i.cohort).length,
    "\"populationsMeasured\":" ++ toString (measuredPops i),
    "\"score\":" ++ optJson (heimScore i),
    "\"rating\":" ++
      (match rating i with | none => "null" | some r => str (ratingName r))
  ] ++ "}"

def rows : List String := allInputs.map rowJson

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

end ClawBio.Equity
