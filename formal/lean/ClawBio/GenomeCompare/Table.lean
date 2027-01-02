import ClawBio.GenomeCompare.Ibs

/-!
Renders the Lean model's answer for every input of the three genome-compare
spaces, in the exact spelling `formal/scripts/export_genome_compare.py` writes,
and compares it to the committed file.

    cd formal/lean && lake env lean --run ../scripts/genome_compare_table.lean --check

The Python script is the writer: it derives the reference table from the shipped
code and restates the rules independently of both the skill and this model. This
module only checks, so `formal/genome-compare/expected.generated.json` sits
between three encodings of the same decision — the skill, the export script's
restatement, and this model — and any two of them drifting apart fails a check:
the export script's `--check`, this `--check`, or
`tests/formal/test_genome_compare_conformance.py`.

The JSON is written by hand so that nothing beyond the model itself is pulled
in, and so that the bytes can be compared rather than parsed.
-/

namespace ClawBio.GenomeCompare

def target : System.FilePath := "../genome-compare/expected.generated.json"

def quoted (s : String) : String := "\"" ++ s ++ "\""

def optName : Option Relationship → String
  | none => "null"
  | some r => quoted (relationshipName r)

def kindName : Interpretation → String
  | Interpretation.insufficientSites => "insufficient_sites"
  | Interpretation.consistentWith _ => "consistent_with"
  | Interpretation.between _ _ => "between"
  | Interpretation.belowTable _ => "below_table"

/-- The row's `relationship` field: the row the score reached, whichever way it
reached it, and `null` when none was. -/
def namedRow : Interpretation → Option Relationship
  | Interpretation.insufficientSites => none
  | Interpretation.consistentWith r => some r
  | Interpretation.between lower _ => some lower
  | Interpretation.belowTable last => some last

def upperRow : Interpretation → Option Relationship
  | Interpretation.between _ upper => some upper
  | _ => none

def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun p => quoted p.1 ++ ":" ++ p.2) ++ "}"

def ibsRows : List String :=
  allGenoPairs.map fun s =>
    obj [("space", quoted "ibs"),
         ("geno_a", quoted (genoName s.1)),
         ("geno_b", quoted (genoName s.2)),
         ("ibs", ibsJson (ibsAtSite s.1 s.2))]

def countAltRows : List String :=
  allCountInputs.map fun i =>
    obj [("space", quoted "count_alt"),
         ("geno", quoted (genoName i.1)),
         ("ref", quoted (baseName i.2.1)),
         ("alt", quoted (baseName i.2.2)),
         ("dosage", ibsJson (countAlt i.1 i.2.1 i.2.2))]

def interpretRows : List String :=
  allInterpretInputs.map fun p =>
    let verdict := interpret p.1 p.2
    obj [("space", quoted "interpret"),
         ("total_ibs", toString p.1),
         ("n_overlap", toString p.2),
         ("kind", quoted (kindName verdict)),
         ("relationship", optName (namedRow verdict)),
         ("upper", optName (upperRow verdict))]

def rows : List String := ibsRows ++ countAltRows ++ interpretRows

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} disagrees with the Lean model: regenerate with \
        python formal/scripts/export_genome_compare.py and rebuild the proofs"
      return 1
    IO.println s!"{target} agrees with the Lean model ({rows.length} rows)"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.GenomeCompare
