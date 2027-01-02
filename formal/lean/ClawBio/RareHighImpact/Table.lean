import ClawBio.RareHighImpact.Rules

/-!
Renders the Lean model's answer for every input of the two
rare-high-impact-variants spaces, in the exact spelling
`formal/scripts/export_rare_high_impact_variants.py` writes, and compares it to
the committed file.

    cd formal/lean && lake env lean --run ../scripts/rare_high_impact_table.lean --check

The Python script is the writer: it derives the cutoffs and the term
classification from the shipped code and restates the banding and counting
independently of both the skill and this model. This module only checks, so
`formal/rare-high-impact-variants/expected.generated.json` sits between three
encodings of the same decision — the skill, the export script's restatement and
this model — and any two of them drifting apart fails a check.
-/

namespace ClawBio.RareHighImpact

def target : System.FilePath := "../rare-high-impact-variants/expected.generated.json"

def quoted (s : String) : String := "\"" ++ s ++ "\""

def numJson : Option Int → String
  | none => "null"
  | some n => toString n

def natJson : Option Nat → String
  | none => "null"
  | some n => toString n

def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun p => quoted p.1 ++ ":" ++ p.2) ++ "}"

def variantJson (v : Variant) : String :=
  obj [("gt", quoted (gtText v.gt)),
       ("consequence", quoted (annotationText v.annotation)),
       ("af_millionths", numJson v.af)]

def bandRows : List String :=
  allVariants.map fun v =>
    obj [("space", quoted "band"),
         ("sentinel", variantJson sentinel),
         ("variant", variantJson v),
         ("band", quoted (bandName (band v))),
         ("zygosity", quoted (zygosityName (zygosityOf v.gt)))]

/-- The nine count fields, `null` for each when the input is refused. -/
def summaryFields (o : Outcome) : List (String × String) :=
  let pick : (Summary → Nat) → String := fun f =>
    match o with
    | Outcome.refused => "null"
    | Outcome.reported s => toString (f s)
  [("processed", pick Summary.processed),
   ("carried", pick Summary.carried),
   ("annotated_carried", pick Summary.annotatedCarried),
   ("high_impact_carried", pick Summary.highImpactCarried),
   ("headline", pick Summary.headline),
   ("ultra_rare", pick Summary.ultraRare),
   ("rare", pick Summary.rare),
   ("frequency_unknown", pick Summary.frequencyUnknown),
   ("common", pick Summary.common)]

def summaryRows : List String :=
  allVariantLists.map fun vs =>
    let o := analyse vs
    obj ([("space", quoted "summary"),
          ("variants", "[" ++ String.intercalate "," (vs.map variantJson) ++ "]"),
          ("outcome", quoted (match o with
                              | Outcome.refused => "refused"
                              | Outcome.reported _ => "reported"))] ++ summaryFields o)

def rows : List String := bandRows ++ summaryRows

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} disagrees with the Lean model: regenerate with \
        python formal/scripts/export_rare_high_impact_variants.py and rebuild the proofs"
      return 1
    IO.println s!"{target} agrees with the Lean model ({rows.length} rows)"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.RareHighImpact
