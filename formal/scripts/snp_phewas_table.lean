import ClawBio.Phewas.Table

/-! Checks `formal/snp-phewas/expected.generated.json` against the Lean model, or
rewrites it. The writer is `formal/scripts/export_snp_phewas.py`; this entry
point exists so the model's modules define no `main` and can all be imported
together.

    cd formal/lean && lake env lean --run ../scripts/snp_phewas_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.Phewas.writeTable args
