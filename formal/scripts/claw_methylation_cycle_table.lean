import ClawBio.Methylation.Table

/-! Writes `formal/claw-methylation-cycle/expected.generated.json`, or with
`--check` fails if the committed copy is stale. The rendering lives in
`ClawBio/Methylation/Table.lean`; this file is only the entry point, so the
model's modules define no `main` and can all be imported together from
`ClawBio.lean`.

    cd formal/lean
    lake env lean --run ../scripts/claw_methylation_cycle_table.lean
    cd formal/lean
    lake env lean --run ../scripts/claw_methylation_cycle_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.Methylation.writeTable args
