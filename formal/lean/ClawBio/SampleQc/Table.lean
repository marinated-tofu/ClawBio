import ClawBio.SampleQc.Triage

/-!
# The sample-qc-triage input space, as JSON

Writes every input of the model in `Triage.lean` and what the model answers
for it, for `tests/formal/test_sample_qc_conformance.py` to replay through the
real `analyze_records`. A mismatch means the model and the implementation have
drifted.

The row rendering lives here rather than in the shared `Tables.lean`
executable so that this skill's table can be regenerated on its own:

    cd formal/lean && lake env lean --run ../scripts/sample_qc_table.lean
    cd formal/lean && lake env lean --run ../scripts/sample_qc_table.lean --check

The JSON is written by hand rather than with a library, so this pulls in
nothing beyond the model. The enumeration is a nest of `for` loops rather than
`allInputs.map`: 31,104 rows is more than `List.map` will walk in the
interpreter without overflowing its stack.
-/

namespace ClawBio.SampleQc

def jsonStr (s : String) : String := "\"" ++ s ++ "\""

def fingerprintJson : Option Int → String
  | none => "null"
  | some v => toString v

/-- One input and the model's answer for it, as a row of values in the order
`fields` below names them. Metric values are in the units `Triage.lean`
documents: hundredths of a percent, and tenths for the read-depth z-like
score.

Rows are arrays rather than objects because there are 31,104 of them and
repeating eleven key names on each costs three megabytes of repository for
nothing. -/
def rowJson (i : Input) : String :=
  "[" ++ String.intercalate "," [
    jsonStr (sexCheckName i.sex),
    fingerprintJson i.fingerprint,
    toString i.complexity,
    toString i.duplicate,
    toString i.contamination,
    toString i.mapped,
    toString i.mito,
    toString i.zTenths,
    jsonStr (statusName i.status),
    jsonStr (dominantName i),
    "[" ++ String.intercalate "," (i.issues.map (fun j => jsonStr (issueName j))) ++ "]"
  ] ++ "]"

def fieldsJson : String :=
  "[" ++ String.intercalate "," (["sex", "fingerprint", "complexity", "duplicate",
    "contamination", "mapped", "mito", "zTenths", "status", "dominant",
    "issues"].map jsonStr) ++ "]"

def tableJson : String := Id.run do
  let mut rows : Array String := #[]
  for s in sexValues do
    for f in fingerprintValues do
      for cx in complexityValues do
        for d in duplicateValues do
          for c in contaminationValues do
            for mp in mappedValues do
              for mt in mitoValues do
                for z in zValues do
                  rows := rows.push (rowJson
                    { sex := s, fingerprint := f, complexity := cx, duplicate := d,
                      contamination := c, mapped := mp, mito := mt, zTenths := z })
  return "{\"fields\":" ++ fieldsJson ++ ",\n\"rows\":[\n"
    ++ String.intercalate ",\n" rows.toList ++ "]}\n"

/-- `--check` fails if the committed file is stale, the way
`formal/scripts/export_sample_qc.py --check` does for the thresholds. -/
def writeTable (path : System.FilePath) (args : List String) : IO UInt32 := do
  let text := tableJson
  if args.contains "--check" then
    let current ← IO.FS.readFile path
    if current != text then
      IO.eprintln s!"{path} is stale: regenerate it with formal/scripts/sample_qc_table.lean"
      return 1
    IO.println s!"{path} is up to date"
    return 0
  IO.FS.writeFile path text
  IO.println s!"wrote {path}"
  return 0

end ClawBio.SampleQc
