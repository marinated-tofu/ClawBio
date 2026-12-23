import ClawBio.Pharmgx.Rules

/-!
# DPYD against CPIC's activity score

A separate module from `Rules.lean` only to bound how much memory one Lean
process needs. The input space is the same `allInputs`, all of it.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-- Keep the two smallest values seen, starting from a pair. Written as a fold
rather than with `List.mergeSort` because Lean's sort is defined by
well-founded recursion and so does not reduce in the kernel, which the proofs
below need. For a list and a starting pair it returns the two smallest of the
list together with that pair, which is what taking the head of a sorted list
would give. -/
def twoSmallest (xs : List Nat) (init : Nat × Nat) : Nat × Nat :=
  xs.foldl (fun (a, b) x => if x < a then (x, a) else if x < b then (a, x) else (a, b)) init

/-- CPIC's DPYD activity score in half units, so it stays on `Nat`:
no function 0, decreased function 1, normal 2. Two normal copies are the
baseline a diplotype starts from, and each variant allele replaces one. -/
def dpydScore (g : Gene) (calls : Calls) : Nat :=
  let variantCopies :=
    (detected g calls).flatMap fun h =>
      List.replicate h.copies (if h.effect == Effect.noFunction then 0 else 1)
  let (a, b) := twoSmallest variantCopies (2, 2)
  a + b

def dpydExpected (score : Nat) : Phenotype :=
  if score ≤ 1 then Phenotype.called "Poor Metabolizer"
  else if score ≤ 3 then Phenotype.called "Intermediate Metabolizer"
  else Phenotype.called "Normal Metabolizer"

/-- **4. DPYD matches CPIC's activity score** with the two lowest-function
alleles presumed in trans, which is CPIC's rule for unphased data and what
PR #499 established. `Dpyd.lean` proves what this rests on for any number of
variant alleles. -/
theorem dpydFollowsCpic :
    allInputs.all (fun (g, calls) =>
      g.kind != Kind.dpyd
        || !fullyTested calls
        || (call g calls).phenotype == dpydExpected (dpydScore g calls)) = true := by
  decide +kernel

end ClawBio.Pharmgx
