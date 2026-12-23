import ClawBio.Nutrigx.Score

/-!
Renders the nutrigx model's two input spaces, and what the model answers for
each input, as the JSON that `tests/formal/test_nutrigx_conformance.py`
replays through the real Python.

It is written by hand rather than with a library, so this module pulls in
nothing beyond the model itself. Nothing in `Rules.lean` or `Findings.lean`
depends on it: the rendering functions use Lean's String operations, which do
not reduce in the kernel.

    cd formal/lean
    lake env lean --run ClawBio/Nutrigx/Table.lean            # write the JSON
    lake env lean --run ClawBio/Nutrigx/Table.lean --check     # fail if stale
-/

namespace ClawBio.Nutrigx

def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

def jstr (s : String) : String := "\"" ++ esc s ++ "\""

def jnat : Option Nat → String
  | none => "null"
  | some k => toString k

/-- The `normalised` field the Python returns: the genotype a `found` call was
counted off, the genotype as reported for an `allele_mismatch`, and `None`
otherwise. -/
def Call.normalisedField : Call → Option String
  | Call.found _ g => some g.render
  | Call.mismatch g => some g.render
  | _ => none

def jopt : Option String → String
  | none => "null"
  | some s => jstr s

def callRows : List String :=
  allCallInputs.map fun (s, g) =>
    let c := callSnp s g
    "{" ++ String.intercalate "," [
      "\"rsid\":" ++ jstr s.rsid,
      "\"genotype\":" ++ jstr g.render,
      "\"status\":" ++ jstr c.status,
      "\"risk_count\":" ++ jnat c.copies,
      "\"normalised\":" ++ jopt c.normalisedField
    ] ++ "}"

def jcall : Option Nat → String
  | none => "-1"
  | some k => toString k

def scoreRows : List String :=
  allInputs.map fun (d, calls) =>
    let r := scoreDomain d calls
    "{" ++ String.intercalate "," [
      "\"domain\":" ++ jstr d.name,
      "\"calls\":[" ++ String.intercalate "," (calls.map jcall) ++ "]",
      -- The exact score is `10 * scoreNum / scoreDen` on the 0-10 scale.
      "\"scoreNum\":" ++ toString (10 * numerator d calls),
      "\"scoreDen\":" ++ toString (denominator d calls),
      "\"scoreHundredths\":" ++ jnat r.score,
      "\"scoreRange\":" ++ (match r.scoreRange with
                           | none => "null"
                           | some (lo, hi) => s!"[{lo},{hi}]"),
      "\"category\":" ++ jstr r.category.name,
      "\"tested\":" ++ toString r.tested,
      "\"missing\":" ++ toString r.missing,
      "\"coverage\":" ++ jstr (coverage r)
    ] ++ "}"

def tableJson : String :=
  "{\n\"calls\":[" ++ String.intercalate ",\n" callRows ++ "],\n"
    ++ "\"scores\":[" ++ String.intercalate ",\n" scoreRows ++ "]\n}\n"


/-- Writing the table out is a side job of the model, so it lives here rather
than in `Tables.lean`, which other skills' models share. -/
def writeTable (args : List String) : IO UInt32 := do
  let path : System.FilePath := "../nutrigx/expected.generated.json"
  let text := tableJson
  if args.contains "--check" then
    let current ← (do
      if ← path.pathExists then IO.FS.readFile path else pure "")
    if current != text then
      IO.eprintln s!"{path} is stale: run lake env lean --run ../scripts/nutrigx_table.lean"
      return 1
    return 0
  IO.FS.createDirAll path.parent.get!
  IO.FS.writeFile path text
  IO.println s!"wrote {callRows.length} call rows and \
{scoreRows.length} score rows to {path}"
  return 0

end ClawBio.Nutrigx
