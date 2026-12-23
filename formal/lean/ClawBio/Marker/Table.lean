import ClawBio.Marker.Dominance

/-!
Writes the Lean model's input space, and what it answers for each input, for
`tests/formal/test_marker_conformance.py` to replay through the real Python.

    cd formal/lean && lake env lean --run ../scripts/marker_table.lean
    cd formal/lean && lake env lean --run ../scripts/marker_table.lean --check

The top-level `Tables.lean` executable covers the other two skills; this one
is kept separate so adding marker coverage touches none of their files. The
JSON is written by hand so nothing beyond the model itself is pulled in.
-/

namespace ClawBio.Marker

def target : System.FilePath := "../marker/expected.generated.json"

def rows : List String :=
  allInputs.map fun vs =>
    "{" ++ String.intercalate "," [
      "\"levels\":[" ++ String.intercalate "," (vs.map levelJson) ++ "]",
      -- null means the model says the spot is refused: `_check_level` raises
      -- and the row produces no output at all.
      "\"region\":" ++ callJson (call vs),
      "\"hotspot\":" ++ (if hotspot vs then "true" else "false"),
      "\"reason\":" ++ (if hasReason vs then "true" else "false")
    ] ++ "}"

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} is stale: run lake env lean --run ../scripts/marker_table.lean"
      return 1
    IO.println s!"{target} is up to date"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.Marker
