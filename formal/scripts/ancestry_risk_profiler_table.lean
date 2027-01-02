import ClawBio.AncestryGate.Table

/-! Checks `formal/ancestry-risk-profiler/expected.generated.json` against the
Lean model, or rewrites it. The writer is
`formal/scripts/export_ancestry_risk_profiler.py`; this entry point exists so the
model's modules define no `main` and can all be imported together.

    cd formal/lean && lake env lean --run ../scripts/ancestry_risk_profiler_table.lean --check
-/
def main (args : List String) : IO UInt32 := ClawBio.AncestryGate.writeTable args
