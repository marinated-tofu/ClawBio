import ClawBio.Pharmgx.Call

/-!
# The rules pharmgx-reporter keeps

Each theorem here holds for every gene and every alt-allele count vector:
1,744 inputs. These are not model checks. `decide` asks Lean's kernel to
evaluate the proposition, and what the kernel accepts is a proof term for
exactly the statement written down. No `native_decide`, so the compiler stays
out of the trusted base.

Three things keep that from being a hollow guarantee:

* `Call.lean` is checked against the real Python for every one of these inputs
  by `tests/formal/test_pharmgx_conformance.py`, so the subject of these
  proofs is the shipped behaviour and not a convenient idealisation.
* `inputsComplete` pins the input space down, so narrowing what "every input"
  means would have to break a theorem first.
* `Dpyd.lean` proves the DPYD claim for any number of variant alleles, past
  anything an enumeration can reach.

Out of scope: genotype strings that are not plain ref/alt calls (no-calls such
as `--`, strand flips, tri-allelic sites). The model works on copy counts, so
it says nothing about those.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000

/-- The input space is every gene with every count vector of its own length:
four choices per SNP, so `4 ^ k` for a gene with k SNPs. -/
theorem inputsComplete :
    allInputs.length = (genes.map (fun g => 4 ^ g.variants.length)).sum := by
  decide

theorem inputCount : allInputs.length = 1744 := by decide

/-- Every count vector has one entry per variant, so no gene is checked on a
vector that silently ignores one of its SNPs. -/
theorem callsMatchVariants :
    allInputs.all (fun (g, calls) => calls.length == g.variants.length) = true := by
  decide

/-- A fully genotyped input: every SNP is on the chip. -/
def fullyTested (calls : Calls) : Bool := calls.all Option.isSome

/-- Whether the report declined to call a phenotype. -/
def isIndeterminate : Phenotype → Bool
  | Phenotype.called _ => false
  | Phenotype.unmapped => false
  | _ => true

/-- **1. Every fully genotyped result maps to a phenotype in the gene's table.**
Nothing falls through to Python's `Unknown (unmapped diplotype: ...)`. -/
theorem fullyTestedIsMapped :
    allInputs.all (fun (g, calls) =>
      !fullyTested calls || (call g calls).phenotype != Phenotype.unmapped) = true := by
  decide

/-- **2. A detected no-function allele never reports normal metabolism.** -/
theorem noFunctionIsNeverNormal :
    allInputs.all (fun (g, calls) =>
      !fullyTested calls
        || !(detected g calls).any (fun h => h.effect == Effect.noFunction)
        || (call g calls).phenotype != Phenotype.called "Normal Metabolizer") = true := by
  decide

/-- How many no-function copies an input carries. -/
def noFunctionCopies (g : Gene) (calls : Calls) : Nat :=
  ((detected g calls).filter (fun h => h.effect == Effect.noFunction)).foldl
    (fun acc h => acc + h.copies) 0

/-- **3. Two no-function alleles are always a poor metabolizer**, whichever
variants carry them. This is the rule the DPYD under-call in PR #499 broke.
CYP3A5 spells the same tier "CYP3A5 Non-expressor". -/
theorem twoNoFunctionAllelesArePoor :
    allInputs.all (fun (g, calls) =>
      !fullyTested calls
        || noFunctionCopies g calls < 2
        || isIndeterminate (call g calls).phenotype
        || (call g calls).phenotype ==
             Phenotype.called (if g.name == "CYP3A5" then "CYP3A5 Non-expressor"
                               else "Poor Metabolizer")) = true := by
  decide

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
  decide

/-- **5. A call names two alleles or says why it cannot.** Every result is a
pair of allele names, or one of the explicit "cannot tell" outcomes. -/
theorem everyResultIsNamedOrDeclined :
    allInputs.all (fun (g, calls) =>
      match (call g calls).diplotype with
      | Diplotype.alleles a1 a2 _ => a1 != "" && a2 != ""
      | _ => isIndeterminate (call g calls).phenotype) = true := by
  decide

/-- **6. The diplotype and the phenotype never disagree about whether a call
was made.** A structured diplotype that names two alleles and a phenotype that
declined to call, or the reverse, would be a report that contradicts itself. -/
theorem diplotypeAndPhenotypeAgree :
    allInputs.all (fun (g, calls) =>
      let r := call g calls
      match r.diplotype with
      | Diplotype.alleles _ _ none => !isIndeterminate r.phenotype
      | Diplotype.notTested => r.phenotype == Phenotype.notGenotyped
      | Diplotype.phaseAmbiguity _ => isIndeterminate r.phenotype
      | Diplotype.alleles _ _ (some _) => true) = true := by
  decide

end ClawBio.Pharmgx
