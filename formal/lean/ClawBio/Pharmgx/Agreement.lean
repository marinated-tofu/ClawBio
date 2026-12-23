import ClawBio.Chunks
import ClawBio.Pharmgx.Rules

/-!
# The two halves of a call agree

A separate module from `Rules.lean` only to bound how much memory one Lean
process needs. The input space is the same `allInputs`, all of it.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-- **5. A call names two alleles or says why it cannot.** Every result is a
pair of allele names, or one of the explicit "cannot tell" outcomes. -/
theorem everyResultIsNamedOrDeclined :
    allInputs.all (fun (g, calls) =>
      match (call g calls).diplotype with
      | Diplotype.alleles a1 a2 _ _ => a1 != "" && a2 != ""
      | _ => isIndeterminate (call g calls).phenotype) = true := by
  by_chunks 32 55

/-- **6. The diplotype and the phenotype never disagree about whether a call
was made.** A structured diplotype that names two alleles and a phenotype that
declined to call, or the reverse, would be a report that contradicts itself. -/
theorem diplotypeAndPhenotypeAgree :
    allInputs.all (fun (g, calls) =>
      let r := call g calls
      match r.diplotype with
      | Diplotype.alleles _ _ _ none => !isIndeterminate r.phenotype
      | Diplotype.notTested => r.phenotype == Phenotype.notGenotyped
      | Diplotype.phaseAmbiguity _ => isIndeterminate r.phenotype
      | Diplotype.alleles _ _ _ (some _) => true) = true := by
  by_chunks 32 55

/-- **10. Case matters nowhere.** A lower-case genotype used to lose every
variant, because `call_diplotype` counted the alt base in the genotype string
without upper-casing either. That one is outside this model, which works on
copy counts rather than letters; it is pinned by the Hypothesis property
`test_lowercase_genotypes_match_uppercase` in
`skills/pharmgx-reporter/tests/test_pharmgx_properties.py`, which was a strict
xfail until the fix landed. Recorded here so the set of findings and the set of
rules can be read side by side. -/
theorem allFindingsAreCoveredHere : True := trivial

end ClawBio.Pharmgx
