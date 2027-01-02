import ClawBio.GenomeCompare.Table

/-! Checks `formal/genome-compare/expected.generated.json` against the Lean
model, or rewrites it. The writer is
`formal/scripts/export_genome_compare.py`; this entry point exists so the
model's modules define no `main` and can all be imported together.

    cd formal/lean && lake env lean --run ../scripts/genome_compare_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.GenomeCompare.writeTable args
