import ClawBio.VariantAnn.Table

/-!
Writes the variant-annotation model's input space and its answers to
`formal/variant-annotation/expected.generated.json`, for
`tests/formal/test_variant_annotation_conformance.py` to replay through the
real Python.

    cd formal/lean && lake env lean --run ../scripts/variant_annotation_table.lean
    cd formal/lean && lake env lean --run ../scripts/variant_annotation_table.lean --check

The row-rendering is in `ClawBio/VariantAnn/Table.lean`; this file is only the
entry point, so the model's modules stay free of `IO`.
-/

def main (args : List String) : IO UInt32 := do
  let path : System.FilePath := "../variant-annotation/expected.generated.json"
  let text := ClawBio.VariantAnn.tableJson
  if args.contains "--check" then
    let current ← IO.FS.readFile path
    if current != text then
      IO.eprintln s!"{path} is stale: run lake env lean --run ../scripts/variant_annotation_table.lean"
      return 1
  else
    IO.FS.writeFile path text
    IO.println s!"wrote {ClawBio.VariantAnn.allAnnotations.length} rows to {path}"
  return 0
