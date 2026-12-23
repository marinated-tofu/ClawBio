import ClawBio.SampleQc.Table

/-!
Writes `formal/sample-qc/expected.generated.json` from the Lean model.

    cd formal/lean && lake env lean --run ../scripts/sample_qc_table.lean
    cd formal/lean && lake env lean --run ../scripts/sample_qc_table.lean --check

Run from `formal/lean`, which is where `lake env` puts `LEAN_PATH`; the output
path is relative to that directory. Kept out of the shared `tables` executable
in `formal/lean/Tables.lean` so that this skill's table can be regenerated
without rebuilding the others.
-/

def main (args : List String) : IO UInt32 :=
  ClawBio.SampleQc.writeTable "../sample-qc/expected.generated.json" args
