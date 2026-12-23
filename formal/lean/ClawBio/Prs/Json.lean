import ClawBio.Prs.Score

/-!
Renders the input spaces of `ClawBio.Prs.Score`, and the model's answer for
each input, as JSON for `tests/formal/test_prs_conformance.py` to replay
through the real Python.

`formal/lean/Tables.lean` is the shared entry point for the other skills'
tables and is not edited here, so this module only renders; writing the file
is a three-line script:

    cd formal/lean
    lake env lean --run <script>.lean    -- see formal/prs/expected.generated.json

The JSON is written by hand rather than with a library, so this module pulls
in nothing beyond the model itself. `String.intercalate` is used here and
nowhere a theorem can see it: it does not reduce in the kernel.
-/

namespace ClawBio.Prs

private def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

private def str (s : String) : String := "\"" ++ esc s ++ "\""

private def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun (k, v) => str k ++ ":" ++ v) ++ "}"

private def arr (items : List String) : String :=
  "[" ++ String.intercalate "," items ++ "]"

private def bool : Bool → String
  | true => "true"
  | false => "false"

private def optInt : Option Int → String
  | none => "null"
  | some i => toString i

/-- The genotype's allele slots by name, or null when the rsID is absent. The
conformance test turns each slot into a concrete allele spelling and
concatenates them, twice: once with the alleles of a SNP and once with those
of a one-base deletion. -/
private def slotsJson (g : Genotype) : String :=
  match genotypeSlots g with
  | none => "null"
  | some slots => arr (slots.map fun a => str (alleleName a))

def variantRow (v : Variant) : String :=
  obj [("genotype", str (genotypeName v.genotype)),
       ("slots", slotsJson v.genotype),
       ("weight_units", toString v.weight),
       ("dosage", optInt (dosage v.genotype)),
       ("flipped_dosage", optInt (dosage (flip v.genotype))),
       ("status", str (statusName (status v.genotype))),
       ("contribution_units", toString (contribution v))]

def scoringRow (vs : List Variant) : String :=
  obj [("variants", arr (vs.map fun v =>
          obj [("slots", slotsJson v.genotype),
               ("weight_units", toString v.weight)])),
       ("score_units", toString (score vs)),
       ("reversed_score_units", toString (score vs.reverse)),
       ("variants_used", toString (variantsUsed vs)),
       ("variants_unscorable", toString (variantsUnscorable vs)),
       ("variants_missing", toString (variantsMissing vs))]

def coverageRow (c : Coverage) : String :=
  obj [("n_total", toString c.nTotal),
       ("n_scored", toString c.nScored),
       ("n_with_freq", toString c.nWithFreq),
       ("has_curated", bool c.hasCurated),
       ("method", str (methodName (pctMethod c))),
       ("variants_in_distribution", toString (variantsInDistribution c))]

def percentileRow (p : Int) : String :=
  obj [("percentile_hundredths", toString p),
       ("band", str (bandName (reportedBand p)))]

/-- The whole table: the four input spaces and the model's answers. -/
def tableJson : String :=
  "{\n  \"scale_exponent\": " ++ toString scaleExponent
    ++ ",\n  \"variants\": [\n    "
    ++ String.intercalate ",\n    " (allVariants.map variantRow)
    ++ "\n  ],\n  \"scorings\": [\n    "
    ++ String.intercalate ",\n    " (allScorings.map scoringRow)
    ++ "\n  ],\n  \"coverages\": [\n    "
    ++ String.intercalate ",\n    " (allCoverages.map coverageRow)
    ++ "\n  ],\n  \"percentiles\": [\n    "
    ++ String.intercalate ",\n    " (allPercentiles.map percentileRow)
    ++ "\n  ]\n}\n"

def tablePath : System.FilePath := "../prs/expected.generated.json"

/-- `write` rewrites the committed table; `--check` fails if it is stale. -/
def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile tablePath
    if current != tableJson then
      IO.eprintln s!"{tablePath} is stale"
      return 1
    IO.println s!"{tablePath} is up to date"
    return 0
  else
    IO.FS.writeFile tablePath tableJson
    IO.println s!"wrote {allVariants.length} variant, {allScorings.length} scoring, {allCoverages.length} coverage and {allPercentiles.length} percentile rows to {tablePath}"
    return 0

end ClawBio.Prs
