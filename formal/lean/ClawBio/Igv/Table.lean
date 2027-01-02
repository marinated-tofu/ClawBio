import ClawBio.Igv.Rules

/-!
Renders the Lean model's verdict for every input of the two igv-validator
spaces, in the exact spelling `formal/scripts/export_igv_validator.py` writes,
and compares it to the committed file.

    cd formal/lean && lake env lean --run ../scripts/igv_validator_table.lean --check

The Python script is the writer: it reads the thresholds out of the shipped
module, measures the read-end majority against the real `flag_variant`, and
restates the flag rules independently of both the skill and this model. This
module only checks, so `formal/igv-validator/expected.generated.json` sits
between three encodings of the same decision — the skill, the export script's
restatement and this model — and any two of them drifting apart fails a check.
-/

namespace ClawBio.Igv

def target : System.FilePath := "../igv-validator/expected.generated.json"

def quoted (s : String) : String := "\"" ++ s ++ "\""

def boolJson : Bool → String
  | true => "true"
  | false => "false"

def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun p => quoted p.1 ++ ":" ++ p.2) ++ "}"

def tumorJson (c : Counts) : String :=
  obj [("depth", toString c.depth), ("alt", toString c.alt), ("alt_fwd", toString c.altFwd),
       ("alt_rev", toString c.altRev), ("alt_near_read_end", toString c.altNearEnd)]

def normalJson : Option NormalCounts → String
  | none => "null"
  | some n =>
    obj [("depth", toString n.depth), ("alt", toString n.alt),
         ("other_allele_tenths", toString n.otherTenths)]

def callerJson : Option CallerCounts → String
  | none => "null"
  | some c =>
    obj [("alt", toString c.alt), ("depth", toString c.depth),
         ("vaf_tenths", toString c.vafTenths)]

def rowFor (space : String) (i : Input) : String :=
  obj [("space", quoted space),
       ("is_sv", boolJson i.isSv),
       ("tumor", tumorJson i.t),
       ("normal", normalJson i.n),
       ("caller", callerJson i.caller),
       ("flags", "[" ++ String.intercalate "," ((flagsOf i).map (fun f => quoted (flagName f)))
         ++ "]"),
       ("status", quoted (statusName (statusOf i)))]

def rows : List String :=
  allInputs.map (rowFor "verdict") ++ allCallerInputs.map (rowFor "caller")

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} disagrees with the Lean model: regenerate with \
        python formal/scripts/export_igv_validator.py and rebuild the proofs"
      return 1
    IO.println s!"{target} agrees with the Lean model ({rows.length} rows)"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.Igv
