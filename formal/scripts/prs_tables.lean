import ClawBio.Prs.Json

/-! Writes `formal/prs/expected.generated.json`, or with `--check` fails if the
committed copy is stale. The row rendering lives in `ClawBio/Prs/Json.lean`;
this file is only the entry point, so the model's modules stay free of `IO`.

    cd formal/lean && lake env lean --run ../scripts/prs_tables.lean
    cd formal/lean && lake env lean --run ../scripts/prs_tables.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.Prs.writeTable args
