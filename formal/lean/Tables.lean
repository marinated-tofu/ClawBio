import ClawBio.Pharmgx.Call
import ClawBio.Cnv.Combine

/-!
Writes the input spaces of the Lean models and what they answer for each
input, for `tests/formal/` to replay through the real Python.

    lake exe tables                 # writes both JSON files
    lake exe tables --check         # fails if a committed file is stale

The JSON is written by hand rather than with a library, so this executable
pulls in nothing beyond the models themselves.
-/

open ClawBio

def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

def str (s : String) : String := "\"" ++ esc s ++ "\""

def callJson (c : Option Nat) : String :=
  match c with
  | none => "-1"
  | some k => toString k

def pharmgxRows : List String :=
  Pharmgx.allInputs.map fun (g, calls) =>
    let r := Pharmgx.call g calls
    "{" ++ String.intercalate "," [
      "\"gene\":" ++ str g.name,
      "\"calls\":[" ++ String.intercalate "," (calls.map callJson) ++ "]",
      "\"diplotype\":" ++ str (Pharmgx.renderDiplotype r.diplotype),
      "\"phenotype\":" ++ str (Pharmgx.renderPhenotype r.diplotype r.phenotype)
    ] ++ "}"

def cnvRows : List String :=
  Cnv.allInputs.map fun i =>
    let s := Cnv.score i
    "{" ++ String.intercalate "," [
      "\"cnvType\":" ++ str (Cnv.cnvTypeName i.cnvType),
      "\"section2\":" ++ str (Cnv.section2Name i.section2),
      "\"genes\":" ++ toString i.genes,
      "\"casePoints\":" ++ toString i.casePoints,
      "\"inheritance\":" ++ str (Cnv.inheritanceName i.inheritance),
      "\"score\":" ++ toString s,
      "\"classification\":" ++ str (Cnv.classify s)
    ] ++ "}"

def render (rows : List String) : String :=
  "[" ++ String.intercalate ",\n" rows ++ "]\n"

def targets : List (System.FilePath × List String) :=
  [("../pharmgx/expected.generated.json", pharmgxRows),
   ("../cnv-acmg/expected.generated.json", cnvRows)]

def main (args : List String) : IO UInt32 := do
  let check := args.contains "--check"
  let mut stale := false
  for (path, rows) in targets do
    let text := render rows
    if check then
      let current ← IO.FS.readFile path
      if current != text then
        IO.eprintln s!"{path} is stale: run lake exe tables"
        stale := true
    else
      IO.FS.writeFile path text
      IO.println s!"wrote {rows.length} rows to {path}"
  return if stale then 1 else 0
