import ClawBio.Marker.Table

/-! Writes `formal/marker/expected.generated.json`, or with `--check` fails if
the committed copy is stale. The rendering lives in `ClawBio/Marker/Table.lean`;
this file is only the entry point, so the model's modules define no `main` and
can all be imported together from `ClawBio.lean`.

    cd formal/lean && lake env lean --run ../scripts/marker_table.lean
    cd formal/lean && lake env lean --run ../scripts/marker_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.Marker.writeTable args
