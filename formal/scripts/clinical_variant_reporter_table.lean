import ClawBio.Acmg.Table

/-!
Writes the clinical-variant-reporter model's input spaces and its answers to
`formal/clinical-variant-reporter/expected.generated.json`, for
`tests/formal/test_clinical_variant_reporter_conformance.py` to replay through
the real Python.

    cd formal/lean && lake env lean --run ../scripts/clinical_variant_reporter_table.lean
    cd formal/lean && lake env lean --run ../scripts/clinical_variant_reporter_table.lean --check

The row-rendering is in `ClawBio/Acmg/Table.lean`; this file is only the entry
point, so the model's modules stay free of `IO`.
-/

def main (args : List String) : IO UInt32 := do
  let path : System.FilePath := "../clinical-variant-reporter/expected.generated.json"
  let text := ClawBio.Acmg.tableJson
  if args.contains "--check" then
    let current ← IO.FS.readFile path
    if current != text then
      IO.eprintln s!"{path} is stale: run lake env lean --run ../scripts/clinical_variant_reporter_table.lean"
      return 1
  else
    IO.FS.writeFile path text
    IO.println s!"wrote {ClawBio.Acmg.allEvidence.length} evidence rows and {ClawBio.Acmg.allTallies.length} tally rows to {path}"
  return 0
