import ClawBio.TargetValidation.Table

/-! Checks `formal/target-validation-scorer/expected.generated.json` against the
Lean model, or rewrites it. The writer is
`formal/scripts/export_target_validation_scorer.py`; this entry point exists so
the model's modules define no `main` and can all be imported together.

    cd formal/lean && lake env lean --run ../scripts/target_validation_scorer_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.TargetValidation.writeTable args
