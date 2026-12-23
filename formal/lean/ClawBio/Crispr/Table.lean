import ClawBio.Crispr.Triage

/-!
Renders the triage model's input space and its answers as JSON, for
`tests/formal/test_crispr_conformance.py` to replay through the real Python.

The row-rendering lives here rather than in `Tables.lean` so that this skill's
model stands on its own. To write the file:

    cd formal/lean && lake env lean --run ../scripts/crispr_table.lean

The JSON is written by hand rather than with a library, so nothing beyond the
model itself is pulled in. Nothing in this file is proved about: `String`
functions do not reduce in the kernel, which is exactly why `render` and the
emitter are kept apart from `Rules.lean`.
-/

namespace ClawBio.Crispr

private def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

private def str (s : String) : String := "\"" ++ esc s ++ "\""

def guideJson (x : Guide) : String :=
  "{\"lfc\":" ++ toString x.lfc
    ++ ",\"wellCovered\":" ++ (if x.wellCovered then "true" else "false") ++ "}"

def tableRow (i : Input) : String :=
  let g := geneOf i
  "{" ++ String.intercalate "," [
    "\"shape\":" ++ str (shapeName i.shape),
    "\"median2\":" ++ toString i.median2,
    "\"ess\":" ++ toString i.ess,
    "\"drug\":" ++ toString i.drug,
    "\"covered\":" ++ toString i.covered,
    "\"guides\":[" ++ String.intercalate "," (g.guides.map guideJson) ++ "]",
    "\"guideCount\":" ++ toString (guideCount g),
    "\"wellCoveredCount\":" ++ toString (wellCoveredCount g),
    "\"score\":" ++ toString (scoreOfGene g),
    "\"priority\":" ++ str (render (priorityOf g)),
    "\"reason\":" ++ str (renderReason (reasonOf g))
  ] ++ "}"

def tableJson : String :=
  "[" ++ String.intercalate ",\n" (tableInputs.map tableRow) ++ "]\n"

end ClawBio.Crispr
