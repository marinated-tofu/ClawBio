import ClawBio.Pharmgx.Rules

/-!
# What pharmgx-reporter gets wrong

Two rules a report arguably should keep, each with a counterexample the model
found and Lean proves is real. Both are the star-allele counterpart of the
under-call PR #499 fixed for DPYD. Neither is patched: choosing the fix is a
pharmacogenomics decision, not a verification one.

Each finding is stated twice. First as a theorem that the rule fails, with the
exact input, so the failure is checked rather than asserted; then as a count of
how many inputs fail it, so the scale is on the record. If a fix lands, these
theorems stop compiling, which is the point: a finding cannot be quietly
forgotten.

`tests/formal/test_pharmgx_conformance.py` carries the same two findings
against the real Python, one of them as a `strict=True` xfail, so neither rests
on the Lean model alone.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000

/-- Allele names the reported diplotype mentions. -/
def reportedAlleles : Diplotype → List String
  | Diplotype.alleles a1 a2 _ => [a1, a2]
  | _ => []

/-- A detected allele that the report does not mention, where the report still
made a confident call. -/
def droppedAlleles (g : Gene) (calls : Calls) : List String :=
  let r := call g calls
  if isIndeterminate r.phenotype then []
  else
    ((detected g calls).filter fun h =>
        h.effect == Effect.noFunction || h.effect == Effect.decreasedFunction).filterMap
      fun h => if (reportedAlleles r.diplotype).contains h.allele then none else some h.allele

/-- A stand-in for a gene that is not in the table, so the lookups below need
no `Inhabited` instance. `geneLookupsFound` checks neither lookup fell back to
it, which would otherwise make a finding vacuous. -/
def noGene : Gene := ⟨"", Kind.star, "", [], []⟩

def geneNamed (name : String) : Gene := (genes.find? (fun g => g.name == name)).getD noGene

/-- CYP2D6, which has a normal-function allele in its table alongside
decreased-function ones. -/
def cyp2d6 : Gene := geneNamed "CYP2D6"

/-- Homozygous for `*2` (normal function), `*10` and `*41` (both decreased
function), with `*4` and `*6` absent. The variants are in table order:
rs3892097 `*4`, rs5030655 `*6`, rs16947 `*2`, rs1065852 `*10`, rs28371725 `*41`. -/
def threeVariantGenotype : Calls := [some 0, some 0, some 2, some 2, some 2]

/-- **Finding 1. A detected variant allele can be dropped from the diplotype
without the report saying so.**

`call_diplotype` fills two allele slots and discards anything past them. Its
ranking only separates no-function from everything else, so a normal-function
allele takes a slot ahead of a decreased-function one. This patient is
homozygous for two decreased-function alleles and is reported as `*2/*2`,
Normal Metabolizer: both vanish, and the phase-ambiguity guard does not fire,
because it only triggers on a heterozygous no-function allele.

DPYD is unaffected: all four of its alleles are no-function or
decreased-function, so its ranking is total. -/
theorem finding_droppedAlleles :
    droppedAlleles cyp2d6 threeVariantGenotype = ["*10", "*41"]
      ∧ (call cyp2d6 threeVariantGenotype).phenotype = Phenotype.called "Normal Metabolizer" := by
  decide

/-- How many fully genotyped inputs drop a detected allele. On the record so a
fix can be measured against it. -/
theorem finding_droppedAlleles_count :
    (allInputs.filter (fun (g, calls) =>
      fullyTested calls && !(droppedAlleles g calls).isEmpty)).length = 225 := by
  decide

/-- Every way the untested SNPs of an input could turn out. -/
def completions (calls : Calls) : List Calls :=
  calls.foldl
    (fun acc c => acc.flatMap fun pre =>
      (match c with
       | none => [some 0, some 1, some 2]
       | some k => [some k]).map fun x => pre ++ [x])
    [[]]

/-- An input whose confident phenotype a full genotyping could overturn. -/
def unstableOnPartialCoverage (g : Gene) (calls : Calls) : Bool :=
  let r := call g calls
  !fullyTested calls
    && !isIndeterminate r.phenotype
    && (completions calls).any fun full => (call g full).phenotype != r.phenotype

def cyp2c19 : Gene := geneNamed "CYP2C19"

/-- Both genes really are in the table, so neither finding is about `noGene`. -/
theorem geneLookupsFound :
    cyp2d6.name = "CYP2D6" ∧ cyp2d6.variants.length = 5
      ∧ cyp2c19.name = "CYP2C19" ∧ cyp2c19.variants.length = 4 := by
  decide

/-- Only rs12248560 on the chip, homozygous `*17`. Table order: rs4244285
`*2`, rs4986893 `*3`, rs12248560 `*17`, rs28399504 `*4`. -/
def partialChip : Calls := [none, none, some 2, none]

/-- **Finding 2. On partial coverage, a star-allele gene can report a definite
phenotype that full genotyping would overturn.**

With no variant detected, `call_diplotype` appends `(n/m SNPs tested)` and the
phenotype becomes `Indeterminate (incomplete coverage)`. With a variant
detected, the star-allele branch returns a bare diplotype and the untested SNPs
disappear from the report. This patient is reported as an Ultrarapid
Metabolizer on one SNP of four; the same patient on `*2/*2` is a Poor
Metabolizer, the opposite end of the scale.

DPYD already handles this (PR #499, extended in #603): its branch keeps the
coverage note unless the two ranked alleles already settle the call. -/
theorem finding_partialCoverage :
    unstableOnPartialCoverage cyp2c19 partialChip = true
      ∧ (call cyp2c19 partialChip).phenotype = Phenotype.called "Ultrarapid Metabolizer"
      ∧ (call cyp2c19 [some 2, some 0, some 0, some 0]).phenotype
          = Phenotype.called "Poor Metabolizer" := by
  decide

/-- How many partially genotyped inputs give a confident phenotype that a full
genotyping could overturn. -/
theorem finding_partialCoverage_count :
    (allInputs.filter (fun (g, calls) => unstableOnPartialCoverage g calls)).length = 571 := by
  decide

end ClawBio.Pharmgx
