import ClawBio.VariantPrioritizer.Screen

/-!
Renders the variant-prioritizer model's three input spaces, and what the model
answers for each input, as the JSON that
`tests/formal/test_clinical_variant_prioritizer_conformance.py` replays through
the real Python.

The expected values are the **model's**, not the skill's: a table written by
running the Python would make the conformance test compare the implementation
with itself. `formal/scripts/export_clinical_variant_prioritizer.py` goes the
other way, carrying `CATEGORY_RANK` and `COMPLEMENT` into Lean, and has its own
`--check`.

    cd formal/lean
    lake env lean --run ../scripts/clinical_variant_prioritizer_table.lean
    cd formal/lean
    lake env lean --run ../scripts/clinical_variant_prioritizer_table.lean --check
-/

namespace ClawBio.VariantPrioritizer

def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

def jstr (s : String) : String := "\"" ++ esc s ++ "\""

def jbool : Bool → String
  | true => "true"
  | false => "false"

def Zygosity.name : Zygosity → String
  | Zygosity.ref => "ref"
  | Zygosity.het => "het"
  | Zygosity.hom => "hom"

def jzyg : Option Zygosity → String
  | none => "null"
  | some z => jstr z.name

def Genotype.render : Genotype → String
  | Genotype.noCall => ""
  | Genotype.pair x y => x.name ++ y.name

def Inheritance.name : Inheritance → String
  | Inheritance.ar => "ar"
  | Inheritance.ad => "ad"
  | Inheritance.riskFactor => "risk_factor"
  | Inheritance.dominant => "dominant"
  | Inheritance.other => ""

def Severity.name : Severity → String
  | Severity.benignSpectrum => "benign_trait"
  | Severity.other => "other"

def zygosityRows : List String :=
  allZygosityInputs.map fun (r, alt, g) =>
    "{" ++ String.intercalate "," [
      "\"ref\":" ++ jstr r.name,
      "\"alt\":" ++ jstr alt.name,
      "\"genotype\":" ++ jstr g.render,
      "\"zygosity\":" ++ jzyg (callZygosity r alt g)
    ] ++ "}"

def classifyRows : List String :=
  allClassifyInputs.map fun (e, z) =>
    "{" ++ String.intercalate "," [
      "\"pathogenic\":" ++ jbool e.sig.pathogenic,
      "\"benign\":" ++ jbool e.sig.benign,
      "\"uncertain\":" ++ jbool e.sig.uncertain,
      "\"conflicting\":" ++ jbool e.sig.conflicting,
      "\"inheritance\":" ++ jstr e.inheritance.name,
      "\"condition_severity\":" ++ jstr e.severity.name,
      "\"zygosity\":" ++ jstr z.name,
      "\"category\":" ++ jstr (classify e z).name,
      "\"priority\":" ++ toString (rank (classify e z))
    ] ++ "}"

def screenRows : List String :=
  allScreenInputs.map fun l =>
    let sorted := sortFindings l
    "{" ++ String.intercalate "," [
      "\"input\":[" ++ String.intercalate ","
        (l.map fun f => "[" ++ jstr f.category.name ++ "," ++ toString f.gene ++ "]")
        ++ "]",
      "\"order\":[" ++ String.intercalate ","
        (sorted.map fun f => "[" ++ jstr f.category.name ++ "," ++ toString f.gene ++ "]")
        ++ "]",
      "\"loci_tested\":" ++ toString (lociTested l),
      "\"loci_carried\":" ++ toString (lociCarried l),
      "\"counts\":{" ++ String.intercalate ","
        (allCategories.map fun c =>
          jstr c.name ++ ":" ++ toString (countOf l c)) ++ "}",
      "\"actionable_present\":" ++ jbool (actionableFindingPresent l)
    ] ++ "}"

def tableJson : String :=
  "{\n\"zygosity\":[" ++ String.intercalate ",\n" zygosityRows ++ "],\n"
    ++ "\"classify\":[" ++ String.intercalate ",\n" classifyRows ++ "],\n"
    ++ "\"screen\":[" ++ String.intercalate ",\n" screenRows ++ "]\n}\n"

def writeTable (args : List String) : IO UInt32 := do
  let path : System.FilePath :=
    "../clinical-variant-prioritizer/expected.generated.json"
  let text := tableJson
  if args.contains "--check" then
    let current ← (do
      if ← path.pathExists then IO.FS.readFile path else pure "")
    if current != text then
      IO.eprintln s!"{path} is stale: run lake env lean --run \
../scripts/clinical_variant_prioritizer_table.lean"
      return 1
    return 0
  IO.FS.createDirAll path.parent.get!
  IO.FS.writeFile path text
  IO.println s!"wrote {zygosityRows.length} zygosity rows, \
{classifyRows.length} classify rows and {screenRows.length} screen rows to {path}"
  return 0

end ClawBio.VariantPrioritizer
