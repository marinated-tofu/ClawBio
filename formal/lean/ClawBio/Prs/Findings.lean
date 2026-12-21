import ClawBio.Prs.Rules

/-!
# Rules gwas-prs does not keep

Three rules from `Rules.lean` are false of the shipped code. Each is stated
here as a refutation with the counterexample exhibited, so the file fails to
build the day the behaviour changes, rather than going quiet.

Every one of these is also reproduced against the real Python in
`skills/gwas-prs/tests/test_prs_properties.py`, as a
`@pytest.mark.xfail(strict=True)`. Nothing here is patched: AGENTS.md records
findings, it does not fix other people's skills.
-/

namespace ClawBio.Prs

set_option maxRecDepth 1000000

-- ## Finding 1. A dosage is not bounded by 2
--
-- `compute_allele_dosage` loops over the *characters* of the genotype string
-- and counts the ones equal to the effect allele. Its docstring promises
-- "Dosage: 0, 1, or 2". Nothing in it bounds the loop, so the bound holds
-- only as long as the string has at most two characters.
--
-- `clawbio.common.parsers.parse_vcf` joins every called allele into one
-- string, and explicitly supports complete polyploid calls (its own comment:
-- "complete polyploid (``0/1/1``) calls contain no missing allele and remain
-- supported"). A VCF row `GT=1/1/1` at a biallelic SNP therefore reaches
-- `compute_allele_dosage` as `"GGG"` and scores a dosage of 3. This is the
-- `parse_vcf_matrix` bug of AGENTS.md -- dosages promised in 0..2, `1/2`
-- giving 3 -- arriving by a different road.

/-- `compute_allele_dosage`'s loop: one iteration per character of the
genotype string, each contributing 1 when it equals the effect allele. The
model in `Score.lean` fixes the number of slots at two (or one, hemizygous),
which is what makes `dosageInRange` provable there. The real function does
not. -/
def charDosage (slots : List Allele) : Int := (slots.map alleleDosage).sum

/-- On a two-slot spelling the two agree, so `charDosage` really is the same
function the rules are about. -/
theorem charDosageAgreesOnDiploid :
    allGenotypes.all (fun g =>
      match g with
      | Genotype.diploid a b => charDosage [a, b] == dosage g
      | Genotype.hemi a => charDosage [a] == dosage g
      | Genotype.absent => charDosage [] == dosage g) = true := by decide

/-- **Refuted: a dosage is always 0, 1 or 2.** A three-character genotype,
which `parse_vcf` produces for a complete polyploid call, scores 3. -/
theorem dosageExceedsTwo :
    charDosage [Allele.effect, Allele.effect, Allele.effect] = 3 := by decide

/-- The bound does not merely fail at 3: the dosage is whatever the character
count is. For every `n` there is a genotype spelling scoring `n`, so there is
no bound to restore by widening the range check. Universal in `n`. -/
theorem dosageIsUnbounded : ∀ n : Nat, charDosage (List.replicate n Allele.effect) = n := by
  intro n
  induction n with
  | zero => rfl
  | succ k ih => simp [charDosage, List.replicate_succ, List.sum_cons, alleleDosage] at *; omega

-- A hom-*reference* call at an indel site is the same defect with the
-- opposite sign, and it needs no polyploidy. At `REF=AT ALT=A`, `parse_vcf`
-- spells `GT=0/0` as `"ATAT"`. A scoring file whose effect allele is the
-- single base `A` -- the deletion -- is matched character by character, so
-- the two `A` characters of the two *reference* copies count: dosage 2 for a
-- person who carries no copy of the effect allele at all. The genotype's two
-- slots are both the other allele, so the honest answer is 0.

/-- The four character slots of `"ATAT"` scored against effect allele `"A"`:
the `A` of each reference copy counts as an effect allele, the `T` does not.
-/
def indelHomRefSlots : List Allele :=
  [Allele.effect, Allele.third, Allele.effect, Allele.third]

/-- **Refuted: a hom-reference call scores dosage 0.** The genotype is two
copies of the other allele, so `dosage` is 0 by any reading of the data, and
the character count is 2 -- a maximal contribution where there should be
none. -/
theorem indelHomRefScoresAsHomozygousEffect :
    charDosage indelHomRefSlots = 2 ∧
      dosage (Genotype.diploid Allele.other Allele.other) = 0 := by decide

-- ## Finding 2. A genotype that is not a call in these alleles is still scored
--
-- `calculate_prs` decides a variant is usable with `rsid in genotype_dict`
-- and nothing else. It never checks that the genotype consists of the
-- variant's declared alleles, and `other_allele` -- which
-- `parse_scoring_file` does read and store -- is never consulted. So a
-- no-call (`--`, `0`, 23andMe's `I`/`D`), a tri-allelic call, and a genotype
-- reported on the opposite strand all take the same branch as a genuine
-- reference homozygote: dosage 0, counted in `variants_used`, counted in
-- `overlap_fraction`, reported with `"status": "scored"`.

/-- **Refuted: `honestlyScored`** -- every variant counted towards the score
was scored against a genotype made of its own alleles. -/
theorem someScoredGenotypesAreNotCalls :
    allGenotypes.any (fun g => !honestlyScored g) = true := by decide

/-- The counterexamples, named. A no-call and a strand-flipped or tri-allelic
call are both scored, both with dosage 0. -/
theorem noCallIsScoredAsReferenceHomozygote :
    scored (Genotype.diploid Allele.noCall Allele.noCall) = true ∧
      dosage (Genotype.diploid Allele.noCall Allele.noCall) =
        dosage (Genotype.diploid Allele.other Allele.other) := by decide

/-- The tell: for a genuine diploid call the two orientations complement each
other and so sum to 2 (`flipComplementsDosage`); for every diploid genotype
that is not a call in these alleles they sum to less, because the characters
that belong to neither allele are counted by neither orientation. A pipeline
that wanted to detect the problem could test exactly this, and the code does
not -- it reads `other_allele` out of the scoring file and never uses it. -/
theorem orientationsDoNotSumToTwoOnANonCall :
    allGenotypes.all (fun g =>
      match g with
      | Genotype.diploid _ _ => honestlyScored g || dosage g + dosage (flip g) < 2
      | _ => true) = true := by decide

-- ## Finding 3. The band is assigned from a percentile the report never shows
--
-- `estimate_percentile` computes `pct`, reports `round(pct, 1)`, and passes
-- the *unrounded* `pct` to `_assign_risk_category`. Two results that print
-- the same percentile can therefore print different risk bands, and a result
-- can print "95.0th percentile" beside "High" when 95.0 is by the documented
-- cutoff the top of "Elevated".

/-- Percentiles in hundredths, which is one digit finer than the report. -/
def bandOfHundredths (p : Int) : Band :=
  if p ≤ cutLow * 10 then Band.low
  else if p ≤ cutAverage * 10 then Band.average
  else if p ≤ cutElevated * 10 then Band.elevated
  else Band.high

/-- `round(pct, 1)`, on hundredths. Neither value below is a half, so Python's
banker's rounding and this agree. -/
def roundToTenths (p : Int) : Int := (p + 5) / 10

/-- **Refuted: the reported percentile determines the reported band.** 94.96
and 95.04 both print as 95.0, and land in different bands. -/
theorem bandIsNotDeterminedByTheReportedPercentile :
    roundToTenths 9496 = roundToTenths 9504 ∧
      roundToTenths 9496 = cutElevated ∧
      bandOfHundredths 9496 = Band.elevated ∧
      bandOfHundredths 9504 = Band.high := by decide

end ClawBio.Prs
