import ClawBio.Prs.Rules

/-!
# gwas-prs: no outstanding findings

This module used to hold seven rules the skill did not keep, each stated as a
theorem exhibiting its counterexample. All seven are fixed in
`skills/gwas-prs/gwas_prs.py`, so each is now a rule in `Rules.lean` and
nothing is recorded here as a defect.

What is left is a regression pin on the exact inputs that were wrong, which
`Rules.lean` covers only as instances of its general claims. Each theorem below
names the old behaviour, so the diff that brings one back has to delete the
sentence that says it was a bug.

The two limitations that remain are not expressible here and are recorded in
`formal/invariants/gwas-prs.json` instead: a strand flip at a palindromic site
cannot be detected from the genotype (gwas-prs-36), and nothing cross-checks
that the genotype file and the scoring file use the same genome build or the
same rsID build (gwas-prs-37, gwas-prs-38).
-/

namespace ClawBio.Prs

set_option maxRecDepth 1000000

/-- **Was finding 1.** A complete polyploid VCF call, which `parse_vcf`
spells `GGG` for `GT=1/1/1`, scored a dosage of 3. It is now not scored at
all. -/
theorem polyploidCallIsNotScored :
    dosage (Genotype.triploid Allele.effect Allele.effect Allele.effect) = none ∧
      status (Genotype.triploid Allele.effect Allele.effect Allele.effect)
        = Status.unscorable := by
  decide

/-- **Was finding 3.** At an indel site written `REF=AT ALT=A`, `parse_vcf`
spells a hom-reference call `ATAT`. Counting characters matched the `A` of
each reference copy and returned 2 -- a maximal contribution for someone
carrying no copy of the effect allele. Read as whole alleles it is
other+other: dosage 0, and the het call is 1. The conformance test replays
every genotype in this spelling, so the two agree on all of them. -/
theorem indelHomReferenceScoresZero :
    dosage (Genotype.diploid Allele.other Allele.other) = some 0 ∧
      dosage (Genotype.diploid Allele.effect Allele.other) = some 1 ∧
      dosage (Genotype.diploid Allele.effect Allele.effect) = some 2 := by
  decide

/-- **Was finding 2.** A no-call, a third allele and a strand-flipped
genotype all took the reference-homozygote branch: dosage 0, `status`
"scored", counted in `variants_used` and in `overlap_fraction`. They are now
`unscorable`, and an unscorable variant contributes nothing. -/
theorem nonCallsAreUnscorableAndContributeNothing :
    [Genotype.diploid Allele.noCall Allele.noCall,
     Genotype.diploid Allele.third Allele.third,
     Genotype.diploid Allele.effect Allele.noCall,
     Genotype.hemi Allele.third].all (fun g =>
      status g == Status.unscorable
        && contribution { weight := 310000, genotype := g } == 0) = true := by
  decide

/-- **Was finding 2, for the count.** The three counts of a scoring that
holds a no-call and an absent rsID add up to the whole file, and the no-call
is not in `variants_used`. -/
theorem aNonCallIsNotCoverage :
    variantsUsed scorePool = 3 ∧ variantsUnscorable scorePool = 2
      ∧ variantsMissing scorePool = 1
      ∧ variantsUsed scorePool + variantsUnscorable scorePool
          + variantsMissing scorePool = scorePool.length := by
  decide

/-- **Was findings 5 and 6.** A percentile from 3 of 77 frequencies, and one
from a full-panel reference with 8 of 77 variants genotyped, were both
reported as confident bands.

What changed is the frequency coverage, not the genotype coverage. The first
conjunct below is deliberately `alleleFrequency`: every variant that scored
has a frequency, which is what `alleleFrequencyNeedsEveryScoredVariant`
requires, so that coverage still produces a percentile. The gate on how much
of the panel scored at all is `nScored >= 3` and nothing else, which is a
separate and still-open weakness, recorded in
`formal/invariants/gwas-prs.json`. -/
theorem partialFrequencyCoverageGetsNoPercentile :
    pctMethod { nTotal := 8, nScored := 3, nWithFreq := 3, hasCurated := true }
        = PctMethod.alleleFrequency ∧
      pctMethod { nTotal := 8, nScored := 3, nWithFreq := 1, hasCurated := true }
        = PctMethod.unavailable ∧
      pctMethod { nTotal := 8, nScored := 3, nWithFreq := 0, hasCurated := false }
        = PctMethod.unavailable ∧
      pctMethod { nTotal := 8, nScored := 8, nWithFreq := 0, hasCurated := true }
        = PctMethod.curatedReference := by
  decide

/-- **Was finding 7.** 94.96 and 95.04 both print "95.0" and used to print the
bands "Elevated" and "High". Both are now the band of 95.0, which by the
documented cutoff is "Elevated". -/
theorem theOldBandDisagreementIsGone :
    reportedBand 9496 = reportedBand 9504 ∧ reportedBand 9496 = Band.elevated := by
  decide

end ClawBio.Prs
