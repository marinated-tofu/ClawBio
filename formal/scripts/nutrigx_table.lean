import ClawBio.Nutrigx.Table

/-! Writes `formal/nutrigx/expected.generated.json`, or with `--check` fails if
the committed copy is stale. The rendering lives in
`ClawBio/Nutrigx/Table.lean`; this file is only the entry point, so the model's
modules define no `main` and can all be imported together from `ClawBio.lean`.

    cd formal/lean && lake env lean --run ../scripts/nutrigx_table.lean
    cd formal/lean && lake env lean --run ../scripts/nutrigx_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.Nutrigx.writeTable args
