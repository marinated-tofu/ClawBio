import ClawBio.RareHighImpact.Table

/-! Checks `formal/rare-high-impact-variants/expected.generated.json` against
the Lean model, or rewrites it. The writer is
`formal/scripts/export_rare_high_impact_variants.py`; this entry point exists so
the model's modules define no `main` and can all be imported together.

    cd formal/lean && lake env lean --run ../scripts/rare_high_impact_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.RareHighImpact.writeTable args
