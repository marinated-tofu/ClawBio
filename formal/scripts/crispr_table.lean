import ClawBio.Crispr.Table

/-!
Writes the crispr-screen-triage model's input space and its answers to
`formal/crispr/expected.generated.json`, for
`tests/formal/test_crispr_conformance.py` to replay through the real Python.

    cd formal/lean && lake env lean --run ../scripts/crispr_table.lean
    cd formal/lean && lake env lean --run ../scripts/crispr_table.lean --check

The row-rendering is in `ClawBio/Crispr/Table.lean`; this file is only the
entry point, so the model's modules stay free of `IO`.
-/

def main (args : List String) : IO UInt32 := do
  let path : System.FilePath := "../crispr/expected.generated.json"
  let text := ClawBio.Crispr.tableJson
  if args.contains "--check" then
    let current ← IO.FS.readFile path
    if current != text then
      IO.eprintln s!"{path} is stale: run lake env lean --run ../scripts/crispr_table.lean"
      return 1
  else
    IO.FS.writeFile path text
    IO.println s!"wrote {ClawBio.Crispr.tableInputs.length} rows to {path}"
  return 0
