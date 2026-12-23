import ClawBio.Pharmgx.Call

/-!
# The rules pharmgx-reporter keeps

Each theorem here holds for every gene and every alt-allele count vector:
1,744 inputs. These are not model checks. `decide` asks Lean's kernel to
evaluate the proposition, and what the kernel accepts is a proof term for
exactly the statement written down. `+kernel` only skips the elaborator's own
duplicate evaluation, which the coverage rule made expensive; the check that
counts is still the kernel's. No `native_decide`, so the compiler stays out of
the trusted base.

Three things keep that from being a hollow guarantee:

* `Call.lean` is checked against the real Python for every one of these inputs
  by `tests/formal/test_pharmgx_conformance.py`, so the subject of these
  proofs is the shipped behaviour and not a convenient idealisation.
* `inputsComplete` pins the input space down, so narrowing what "every input"
  means would have to break a theorem first.
* `Dpyd.lean` proves the DPYD claim for any number of variant alleles, past
  anything an enumeration can reach.

Rule 4 is in `Cpic.lean`, 5 and 6 in `Agreement.lean`, 7 and 8 in
`Disclosure.lean`, 9 in `Coverage.lean`. The split bounds how much memory one
Lean process needs; every rule still ranges over all of `allInputs`.

Out of scope: genotype strings that are not plain ref/alt calls (no-calls such
as `--`, strand flips, tri-allelic sites). The model works on copy counts, so
it says nothing about those.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000
-- The coverage rule enumerates every genotype of the ungenotyped SNPs, so the
-- kernel does more work per input than it did before the fix.
set_option maxHeartbeats 4000000

/-- The input space is every gene with every count vector of its own length:
four choices per SNP, so `4 ^ k` for a gene with k SNPs. -/
theorem inputsComplete :
    allInputs.length = (genes.map (fun g => 4 ^ g.variants.length)).sum := by
  decide +kernel

theorem inputCount : allInputs.length = 1744 := by decide +kernel

/-- Every count vector has one entry per variant, so no gene is checked on a
vector that silently ignores one of its SNPs. -/
theorem callsMatchVariants :
    allInputs.all (fun (g, calls) => calls.length == g.variants.length) = true := by
  decide +kernel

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
  decide +kernel

/-- **2. A detected no-function allele never reports normal metabolism.** -/
theorem noFunctionIsNeverNormal :
    allInputs.all (fun (g, calls) =>
      !fullyTested calls
        || !(detected g calls).any (fun h => h.effect == Effect.noFunction)
        || (call g calls).phenotype != Phenotype.called "Normal Metabolizer") = true := by
  decide +kernel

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
  decide +kernel

end ClawBio.Pharmgx
