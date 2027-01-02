import ClawBio.GenomeCompare.Rules

/-!
# The genome-compare inputs that used to be miscalled

Two defects were found by stating the rules in `Rules.lean` and checking them,
and both were reproduced by running the shipped code before anything was
changed. Each is kept here as a theorem about the *corrected* behaviour on the
same input, so the historical bug has a named test rather than only a general
rule it would violate.

Both are also pinned against the real Python in
`skills/genome-compare/tests/test_genome_compare.py`.
-/

namespace ClawBio.GenomeCompare

/-! ## 1. A relationship read off an empty overlap

Reproduced with

    uv run --no-sync python -c "...; print(m.compute_ibs({'rs1':'AA'},{'rs2':'AA'})); \
      print(m._interpret_ibs(0.0))"

which printed `(0.0, 0, 0, {})` and then

> Your IBS score (0.0000) is below typical **african vs east asian** (0.680),
> suggesting distant or cross-continental ancestry.

`compute_ibs` returned an IBS of `0.0` when the two files shared no rsID at all,
and `_interpret_ibs` fell through the whole descending reference table, so two
genomes with nothing in common were reported as distant cross-continental
ancestry rather than as not comparable. `generate_report` then raised
`ZeroDivisionError` on `n_concordant / n_overlap` on its way to printing it.

`compute_ibs` now returns no score at all, and `_interpret_ibs` refuses. -/

theorem noOverlapIsNotTheBottomOfTheTable :
    report [] = Interpretation.insufficientSites := by decide

theorem zeroOverTheWholeGenomeIsNotCrossContinentalAncestry :
    interpret 0 0 = Interpretation.insufficientSites ∧
      interpret 0 0 ≠ Interpretation.belowTable Relationship.africanVsEastAsian := by
  decide

/-- The same for a handful of sites rather than none: four shared SNPs, all
identical, is an IBS of 1.0000, and used to read as "consistent with identical
twins / same person". -/
theorem fourIdenticalSitesAreNotAnIdenticalTwin :
    interpret 8 4 = Interpretation.insufficientSites := by decide

/-! ## 2. A mismatch read off a ploidy disagreement

Reproduced with

    uv run --no-sync python -c "...; print(m._ibs_at_site('A', 'AA'))"

which printed `0` — "no alleles shared" — for a haploid call against a diploid
call carrying that very allele. The `len(geno_a) < 2 or len(geno_b) < 2` branch
returned 0 rather than refusing. `clawbio/common/parsers.parse_23andme` strips
`-`, so a half no-call `A-` arrives as the single character `A` and meets a
diploid call at the same rsID; the demo pair has no such site, which is why no
test caught it.

`_ibs_at_site` now answers `None`, and `compute_ibs` drops the site rather than
counting it in `n_overlap`. -/

theorem haploidAgainstDiploidIsNotAMismatch :
    ibsAtSite (Geno.haploid Base.a) (Geno.diploid Base.a Base.a) = none ∧
      ibsAtSite (Geno.diploid Base.a Base.a) (Geno.haploid Base.a) = none ∧
      ibsAtSite (Geno.haploid Base.a) (Geno.diploid Base.a Base.g) = none := by
  decide

/-- And the site it used to score 0 is now left out of the comparison entirely,
so it cannot drag the fraction down: one comparable identical site beside one
ploidy disagreement is an IBS of 1.0000 over one site, not 0.5000 over two. -/
theorem aPloidyDisagreementDoesNotLowerTheFraction :
    totalIbs [(Geno.diploid Base.a Base.a, Geno.diploid Base.a Base.a),
              (Geno.haploid Base.a, Geno.diploid Base.a Base.g)] = 2 ∧
      nComparable [(Geno.diploid Base.a Base.a, Geno.diploid Base.a Base.a),
                   (Geno.haploid Base.a, Geno.diploid Base.a Base.g)] = 1 := by
  decide

/-- A genuine haploid pair is still compared: the fix refuses the ploidy
disagreement, not the X, Y and MT calls the branch exists for. The demo pair has
15,502 of them. -/
theorem genuineHaploidPairsAreStillCompared :
    ibsAtSite (Geno.haploid Base.a) (Geno.haploid Base.a) = some 2 ∧
      ibsAtSite (Geno.haploid Base.a) (Geno.haploid Base.t) = some 0 := by
  decide

end ClawBio.GenomeCompare
