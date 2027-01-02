import ClawBio.PrsGate.Table

/-!
Writes `prs-applicability-gate/expected.generated.json` from the Lean model.

    cd formal/lean && lake env lean --run ../scripts/prs_gate_table.lean
    cd formal/lean && lake env lean --run ../scripts/prs_gate_table.lean --check

Run from `formal/lean`, which is where `lake env` puts `LEAN_PATH`; the output
path is relative to that directory. The `main` lives here rather than in
`ClawBio/PrsGate/Table.lean` because two modules that each define `main` cannot
both be imported into one environment, and `ClawBio.lean` must import every
module for the axiom audit to see its theorems.
-/

def main (args : List String) : IO UInt32 :=
  ClawBio.PrsGate.writeTable "../prs-applicability-gate/expected.generated.json" args
