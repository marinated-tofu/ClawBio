import ClawBio.Igv.Table

/-! Checks `formal/igv-validator/expected.generated.json` against the Lean
model, or rewrites it. The writer is `formal/scripts/export_igv_validator.py`;
this entry point exists so the model's modules define no `main` and can all be
imported together.

    cd formal/lean && lake env lean --run ../scripts/igv_validator_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.Igv.writeTable args
