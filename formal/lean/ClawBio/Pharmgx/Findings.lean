import ClawBio.Pharmgx.Disclosure
import ClawBio.Pharmgx.Coverage

/-!
# The defects these proofs found, and the witnesses that they are fixed

The first pass over `pharmgx_reporter.py` found four defects. Three are visible
to this model and are stated as rules in `Rules.lean`; the fourth was a
case-sensitivity bug on genotype strings, which this model does not see because
it works on copy counts rather than letters.

This file keeps the original counterexamples. Each one is now a theorem that
the fixed code gives the right answer on exactly the input that used to give
the wrong one, so a regression has a named test rather than only a general
rule to violate. The historical statements are written out in the docstrings:
what the code did, and what it does now.

`tests/formal/test_pharmgx_conformance.py` replays every one of these inputs
through the real Python, so none of it rests on the Lean model alone.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-- A stand-in for a gene that is not in the table, so the lookups below need
no `Inhabited` instance. `geneLookupsFound` checks neither lookup fell back to
it, which would otherwise make a witness vacuous. -/
def noGene : Gene := ⟨"", Kind.star, "", [], []⟩

def geneNamed (name : String) : Gene := (genes.find? (fun g => g.name == name)).getD noGene

/-- CYP2D6, which has a normal-function allele in its table alongside
decreased-function ones. -/
def cyp2d6 : Gene := geneNamed "CYP2D6"

def cyp2c19 : Gene := geneNamed "CYP2C19"

def cyp3a5 : Gene := geneNamed "CYP3A5"

/-- All three genes really are in the table, so no witness below is about
`noGene`. -/
theorem geneLookupsFound :
    cyp2d6.name = "CYP2D6" ∧ cyp2d6.variants.length = 5
      ∧ cyp2c19.name = "CYP2C19" ∧ cyp2c19.variants.length = 4
      ∧ cyp3a5.name = "CYP3A5" ∧ cyp3a5.variants.length = 3 := by
  decide +kernel

/-- Homozygous for `*2` (normal function), `*10` and `*41` (both decreased
function), with `*4` and `*6` absent. The variants are in table order:
rs3892097 `*4`, rs5030655 `*6`, rs16947 `*2`, rs1065852 `*10`, rs28371725 `*41`. -/
def threeVariantGenotype : Calls := [some 0, some 0, some 2, some 2, some 2]

/-- **Defect 1: a detected variant allele was dropped without the report
saying so.**

`call_diplotype` filled two allele slots and discarded anything past them, and
its ranking only separated no-function from everything else, so a
normal-function allele took a slot ahead of a decreased-function one. This
patient carries six variant copies, four of them decreased function, and was
reported `*2/*2`, **Normal Metabolizer**: both decreased-function alleles
vanished from the page.

The fix ranks every copy by function, so the two that reach the report are the
two least functional, and appends `(+n more variant alleles)` for the rest.
The same patient is now `*10/*10 (+4 more variant alleles)`, **Intermediate
Metabolizer**. -/
theorem fixed_droppedAlleles :
    (call cyp2d6 threeVariantGenotype).diplotype
        = Diplotype.alleles "*10" "*10" 4 none
      ∧ (call cyp2d6 threeVariantGenotype).phenotype
        = Phenotype.called "Intermediate Metabolizer" := by
  decide +kernel

/-- No input anywhere drops a detected allele in silence now. The same filter
counted 225 before the fix. -/
theorem fixed_droppedAlleles_count :
    (allInputs.filter (fun (g, calls) =>
      !(undisclosedAlleles g calls).isEmpty)).length = 0 := by
  rw [List.length_eq_zero_iff, List.filter_eq_nil_iff]
  intro ⟨g, calls⟩ h
  have := List.all_eq_true.mp noAlleleIsDroppedInSilence ⟨g, calls⟩ h
  simpa using this

/-- Only rs12248560 on the chip, homozygous `*17`. Table order: rs4244285
`*2`, rs4986893 `*3`, rs12248560 `*17`, rs28399504 `*4`. -/
def partialChip : Calls := [none, none, some 2, none]

/-- **Defect 2: on partial coverage a star-allele gene published a definite
phenotype that full genotyping would overturn.**

With no variant detected, `call_diplotype` appended `(n/m SNPs tested)` and the
phenotype became `Indeterminate (incomplete coverage)`. With a variant
detected, the star-allele branch returned a bare diplotype and the untested
SNPs disappeared from the report. This patient, typed at one SNP of four, was
reported an **Ultrarapid Metabolizer**; the same patient homozygous `*2` is a
Poor Metabolizer, the opposite end of the scale and the opposite dosing
advice.

The fix tries every genotype of the untested SNPs. If they all agree the call
stands; if they do not, the report says the coverage is incomplete. -/
theorem fixed_partialCoverage :
    (call cyp2c19 partialChip).phenotype = Phenotype.incompleteCoverage 1 4 := by
  decide +kernel

/-- **And the fix is not blanket caution.** A patient homozygous `*2` at
rs4244285 is still called a Poor Metabolizer on one SNP of four, because no
genotype of the other three lifts them out of that tier. A rule that withheld
every partial call would be easy to write and useless; this is the difference
between the two. -/
theorem fixed_partialCoverage_isNotBlanket :
    (call cyp2c19 [some 2, none, none, none]).phenotype
        = Phenotype.called "Poor Metabolizer" := by
  decide +kernel

/-- No confident call can be overturned by an untested SNP now. The same
filter counted 571 before the fix. -/
theorem fixed_partialCoverage_count :
    (allInputs.filter (fun (g, calls) =>
      confidentOnPartialCoverage g calls
        && (completions calls).any (fun full =>
             (call g full).phenotype != (call g calls).phenotype))).length = 0 := by
  rw [List.length_eq_zero_iff, List.filter_eq_nil_iff]
  intro ⟨g, calls⟩ h
  have := List.all_eq_true.mp confidentCallsSurviveFullGenotyping ⟨g, calls⟩ h
  simp only [Bool.or_eq_true, Bool.not_eq_true', List.all_eq_true] at this
  simp only [Bool.and_eq_true, List.any_eq_true, not_and, not_exists]
  intro hc full hfull
  rcases this with hn | hall
  · rw [hn] at hc; cases hc
  · simp [bne, hall full hfull]

/-- **Defect 3, found while fixing the first two: the phase-ambiguity flag
fired on a patient whose phenotype was not in doubt.**

CYP3A5 `*3/*3` is a non-expressor: two no-function copies, the lowest tier
there is. Adding the guard for defect 1 made the heterozygous-pair test fire on
such a patient as soon as a second variant was heterozygous, and the report
declined to call a phenotype that no arrangement of the alleles could change.
The fix skips the flag once two no-function copies are present.

Table order for CYP3A5: rs776746 `*3`, rs10264272 `*6`, rs41303343 `*7`. -/
theorem fixed_phaseAmbiguityOverCall :
    (call cyp3a5 [some 2, some 0, some 0]).phenotype
        = Phenotype.called "CYP3A5 Non-expressor"
      ∧ (call cyp3a5 [some 2, some 1, some 0]).phenotype
        = Phenotype.called "CYP3A5 Non-expressor" := by
  decide +kernel

/-- **Defect 4: a lower-case genotype lost every variant.**

`call_diplotype` counted the alt base in the genotype string without
upper-casing either, so `aa` at a site whose alt is `A` counted zero copies and
the patient was reported homozygous reference. This model works on copy counts,
not letters, so it cannot see the bug; the record of it is the Hypothesis
property `test_lowercase_genotypes_match_uppercase` in
`skills/pharmgx-reporter/tests/test_pharmgx_properties.py`, a strict xfail
until the fix landed and a passing property since. -/
theorem defect4IsOutsideThisModel : True := trivial

end ClawBio.Pharmgx
