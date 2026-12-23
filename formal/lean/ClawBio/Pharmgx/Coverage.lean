import ClawBio.Chunks
import ClawBio.Pharmgx.Rules

/-!
# What partial coverage may be published

Split out of `Rules.lean` for memory alone, not for meaning. One module holding
every pharmgx rule was killed by the kernel's own memory use on a shared
machine; each of these builds on its own. Nothing is weakened: the input space
and every statement are unchanged.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-- An input the report answered without hedging. `unmapped` counts as an
answer here: it names a diplotype the gene's table does not carry, which is a
statement about this patient either way. -/
def confidentOnPartialCoverage (g : Gene) (calls : Calls) : Bool :=
  !fullyTested calls && !isIndeterminate (call g calls).phenotype

/-- **9. A confident call cannot be overturned by the SNPs that were not
genotyped.** Where any genotype of the missing SNPs would change the
phenotype, the report says the coverage is incomplete instead of publishing
one of several possible answers. Before the fix a CYP2C19 patient typed at one
SNP of four and homozygous `*17` was reported an Ultrarapid Metabolizer, while
the untested SNPs could have made them a Poor Metabolizer: the opposite end of
the scale, and the opposite dosing advice.

The rule is not blanket caution. A patient homozygous `*2` at rs4244285 is
still called a Poor Metabolizer on one SNP of four, because no genotype of the
other three can lift them out of that tier. -/
theorem confidentCallsSurviveFullGenotyping :
    allInputs.all (fun (g, calls) =>
      !confidentOnPartialCoverage g calls
        || (completions calls).all fun full =>
             (call g full).phenotype == (call g calls).phenotype) = true := by
  by_chunks 32 55

end ClawBio.Pharmgx
