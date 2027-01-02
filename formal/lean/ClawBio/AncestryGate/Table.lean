import ClawBio.AncestryGate.Rules

/-!
Renders the Lean model's answer for every input of the two ancestry-gate spaces,
in the exact spelling `formal/scripts/export_ancestry_risk_profiler.py` writes,
and compares it to the committed file.

    cd formal/lean && lake env lean --run ../scripts/ancestry_risk_profiler_table.lean --check

The Python script is the writer: it finds the coverage gate, the two band
boundaries and the abstention cutoff by running the shipped code over a grid, and
restates the gate independently of both the skill and this model. This module
only checks, so `formal/ancestry-risk-profiler/expected.generated.json` sits
between three encodings of the same decision — the skill, the export script's
restatement and this model — and any two of them drifting apart fails a check.
-/

namespace ClawBio.AncestryGate

def target : System.FilePath := "../ancestry-risk-profiler/expected.generated.json"

def quoted (s : String) : String := "\"" ++ s ++ "\""

def boolJson (b : Bool) : String := if b then "true" else "false"

def strJson : Option String → String
  | none => "null"
  | some s => quoted s

def natJson : Option Nat → String
  | none => "null"
  | some n => toString n

def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun p => quoted p.1 ++ ":" ++ p.2) ++ "}"

def arr (xs : List String) : String := "[" ++ String.intercalate "," xs ++ "]"

def gateRows : List String :=
  allGateInputs.map fun i =>
    let o := assess i
    obj [("space", quoted "gate"),
         ("override", boolJson i.override),
         ("hits", toString i.hits),
         ("gap_hundredths", toString i.gap),
         ("top_posterior_ten_thousandths", toString i.topPosterior),
         ("outcome", quoted (outcomeName o)),
         ("confidence", strJson ((publishedConfidence o).map confidenceName)),
         ("coverage", natJson (publishedCoverage o)),
         ("scoring", strJson ((scoringOf o).map scoringName)),
         ("note", boolJson (carriesNote o))]

def likelihoodRows : List String :=
  allLikelihoods.map fun xs =>
    obj [("space", quoted "likelihoods"),
         ("log_likelihood_hundredths", arr (xs.map toString)),
         ("populations", arr (allPops.map fun p => quoted (popName p))),
         ("top_hundredths", toString (topTwo xs).1),
         ("second_hundredths", toString (topTwo xs).2),
         ("gap_hundredths", toString (gapOf xs)),
         ("band", quoted (bandName (bandOfLikelihoods xs)))]

def rows : List String := gateRows ++ likelihoodRows

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} disagrees with the Lean model: regenerate with \
        python formal/scripts/export_ancestry_risk_profiler.py and rebuild the proofs"
      return 1
    IO.println s!"{target} agrees with the Lean model ({rows.length} rows)"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.AncestryGate
