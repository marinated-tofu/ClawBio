/-!
# The ClinGen CNV combining rules, in Lean

A mirror of how Sections 1 to 5 of the ClinGen/ACMG CNV scoring metric
(Riggs 2020) add up in `skills/cnv-acmg-classifier/cnv_acmg_classifier.py`,
and of how a total becomes one of the five tiers.

This is the combining layer only. The inputs are what `score_cnv` has decided
by the time it starts adding points: which Section 2 option fired, how many
genes the CNV spans, the curator's case evidence, and the inheritance.
Everything upstream of that (gene overlap, breakpoint geometry, the dosage
map) is covered by the skill's own tests, and
`tests/formal/test_cnv_acmg_conformance.py` builds a real CNV, gene model and
dosage map for each input here and checks the real `score_cnv` agrees.

Points are in hundredths throughout, so the arithmetic is on `Int` rather
than on floats: 99 is ClinGen's 0.99 threshold. Floating point would make the
theorems in `Monotone.lean` about the wrong thing.
-/

namespace ClawBio.Cnv

def pathogenic : Int := 99
def likelyPathogenic : Int := 90
def likelyBenign : Int := -90
def benign : Int := -99
def deNovoPoints : Int := 45
def inheritedPoints : Int := -30
def caseEvidenceCap : Int := 90

inductive CnvType where
  | loss
  | gain
  deriving DecidableEq, Repr

/-- Which Section 2 option fired. `partialLof` is the `_partial_gene_call`
result that scores (2C-1, 2D-4 or 2E with coding sequence involved);
`partialUncertain` covers 2B and the zero-scoring partial calls. -/
inductive Section2 where
  | none
  | benignContainer
  | complete
  | partialLof
  | partialUncertain
  deriving DecidableEq, Repr

inductive Inheritance where
  | unknown
  | deNovo
  | inheritedUnaffected
  deriving DecidableEq, Repr

structure Input where
  cnvType : CnvType
  section2 : Section2
  genes : Nat
  casePoints : Int
  inheritance : Inheritance
  deriving DecidableEq, Repr

/-- `_gene_count_points`. -/
def geneCountPoints : CnvType → Nat → Int
  | CnvType.loss, n => if n ≥ 35 then 90 else if n ≥ 25 then 45 else 0
  | CnvType.gain, n => if n ≥ 50 then 90 else if n ≥ 35 then 45 else 0

def section2Points : Section2 → Int
  | Section2.benignContainer => -100
  | Section2.complete => 100
  | Section2.partialLof => 90
  | _ => 0

/-- Only a complete established or benign call suppresses Section 3; a
zero-scoring partial does not. -/
def suppressesGeneCount : Section2 → Bool
  | Section2.benignContainer => true
  | Section2.complete => true
  | _ => false

/-- Section 1: a CNV has genomic content when it spans a gene or overlaps a
known functional element. `score_cnv` derives this the same way, so it is not
a free input: with no genes and no dosage hit there is nothing to score. -/
def hasContent (i : Input) : Bool := i.genes > 0 || i.section2 != Section2.none

def clamp (x : Int) : Int := max (-caseEvidenceCap) (min caseEvidenceCap x)

def score (i : Input) : Int :=
  if !hasContent i then -60  -- 1B, and score_cnv returns straight away
  else
    section2Points i.section2
      + (if suppressesGeneCount i.section2 then 0 else geneCountPoints i.cnvType i.genes)
      + (if i.casePoints == 0 then 0 else clamp i.casePoints)
      + (match i.inheritance with
         | Inheritance.deNovo => deNovoPoints
         | Inheritance.inheritedUnaffected => inheritedPoints
         | Inheritance.unknown => 0)

/-- `classify_score`. -/
def classify (total : Int) : String :=
  if total ≥ pathogenic then "Pathogenic"
  else if total ≥ likelyPathogenic then "Likely pathogenic"
  else if total > likelyBenign then "Variant of uncertain significance"
  else if total > benign then "Likely benign"
  else "Benign"

/-- The tiers in order, so a rule can say "no weaker than". -/
def rank (total : Int) : Nat :=
  if total ≥ pathogenic then 4
  else if total ≥ likelyPathogenic then 3
  else if total > likelyBenign then 2
  else if total > benign then 1
  else 0

def tierOf (i : Input) : Nat := rank (score i)

-- Names, for the JSON the conformance test reads.

def cnvTypeName : CnvType → String
  | CnvType.loss => "loss"
  | CnvType.gain => "gain"

def section2Name : Section2 → String
  | Section2.none => "none"
  | Section2.benignContainer => "benign_container"
  | Section2.complete => "complete"
  | Section2.partialLof => "partial_lof"
  | Section2.partialUncertain => "partial_uncertain"

def inheritanceName : Inheritance → String
  | Inheritance.unknown => "unknown"
  | Inheritance.deNovo => "de_novo"
  | Inheritance.inheritedUnaffected => "inherited_unaffected"

/-- The boundary values of `_gene_count_points`. Both branches are step
functions of the gene count, so no value between these can change an outcome:
`Monotone.lean` proves that rather than leaving it as a claim. -/
def geneCounts : List Nat := [0, 24, 25, 34, 35, 49, 50]

/-- The boundaries of the Section 4 clamp, either side of it, and zero, which
`score_cnv` treats specially. -/
def casePointValues : List Int := [-200, -90, -10, 0, 10, 90, 200]

def allInputs : List Input :=
  [CnvType.loss, CnvType.gain].flatMap fun t =>
    [Section2.none, Section2.benignContainer, Section2.complete,
     Section2.partialLof, Section2.partialUncertain].flatMap fun s =>
      geneCounts.flatMap fun g =>
        casePointValues.flatMap fun c =>
          [Inheritance.unknown, Inheritance.deNovo, Inheritance.inheritedUnaffected].map fun inh =>
            { cnvType := t, section2 := s, genes := g, casePoints := c, inheritance := inh }

end ClawBio.Cnv
