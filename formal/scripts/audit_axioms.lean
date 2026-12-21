import Lean
import ClawBio

/-!
Checks what the proofs in `ClawBio` actually rest on.

`lake build` succeeding is not by itself evidence of anything: a `sorry` only
warns, and `native_decide` closes a goal by trusting the compiler, which is a
much larger trusted base than Lean's kernel. Either would leave the build green
while the theorem meant less than it looks like it means.

This walks every theorem in the `ClawBio` namespaces and fails if one depends
on an axiom outside Lean's own three (`propext`, `Quot.sound`,
`Classical.choice`). `sorryAx` and `Lean.ofReduceBool`, the axioms behind
`sorry` and `native_decide`, are therefore both rejected.

    cd formal/lean && lake env lean --run ../scripts/audit_axioms.lean
-/

open Lean

/-- Lean's own axioms. Anything else is a hole or an extension of the kernel. -/
def allowedAxioms : List Name := [``propext, ``Quot.sound, ``Classical.choice]

def main : IO UInt32 := do
  let env ← importModules #[{ module := `ClawBio }] {} 0
  let mut bad : Array (Name × Name) := #[]
  let mut checked := 0
  for (name, info) in env.constants.toList do
    unless (`ClawBio).isPrefixOf name do continue
    unless (match info with | ConstantInfo.thmInfo _ => true | _ => false) do continue
    if name.isInternal then continue
    checked := checked + 1
    let (_, s) := ((CollectAxioms.collect name).run env).run {}
    for ax in s.axioms do
      unless allowedAxioms.contains ax do
        bad := bad.push (name, ax)
  if bad.isEmpty then
    IO.println s!"{checked} theorems, all resting on Lean's own axioms alone"
    return 0
  for (name, ax) in bad do
    IO.eprintln s!"{name} depends on {ax}"
  IO.eprintln s!"{bad.size} theorem(s) rest on something beyond Lean's axioms"
  return 1
