import ClawBio.GwasHarmonize.Table

/-! Checks `formal/gwas-sumstats-harmonize/expected.generated.json` against the
Lean model, or rewrites it. The writer is
`formal/scripts/export_gwas_sumstats_harmonize.py`; this entry point exists so
the model's modules define no `main` and can all be imported together.

    cd formal/lean && lake env lean --run ../scripts/gwas_sumstats_harmonize_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.GwasHarmonize.writeTable args
