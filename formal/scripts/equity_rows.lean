import ClawBio.Equity.Rows

/-- Writes `formal/equity/expected.generated.json`, or with `--check` fails if
the committed copy is stale. `Tables.lean` is the equivalent for the other two
skills; this skill's rows are written from here so that `Tables.lean` and the
`tables` executable do not have to change.

    cd formal/lean && lake env lean --run ../scripts/equity_rows.lean
    cd formal/lean && lake env lean --run ../scripts/equity_rows.lean --check
-/
def main (args : List String) : IO UInt32 := do
  let path : System.FilePath := "../equity/expected.generated.json"
  let text := ClawBio.Equity.render
  if args.contains "--check" then
    let current ← IO.FS.readFile path
    if current != text then
      IO.eprintln s!"{path} is stale: run lake env lean --run ../scripts/equity_rows.lean"
      return 1
    return 0
  IO.FS.writeFile path text
  IO.println s!"wrote {ClawBio.Equity.rows.length} rows to {path}"
  return 0
