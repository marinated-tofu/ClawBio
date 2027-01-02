import ClawBio.RareHighImpact.Terms

/-!
# Rare high-impact variants, in Lean

A mirror of the decision layer of
`skills/rare-high-impact-variants/rare_high_impact_variants.py`:

* `_carries_alt` and `_zygosity`, which say whether the sample carries the
  alternate allele and in what dose;
* `_consequence_terms` and `_is_high_impact`, which decide whether a record's
  molecular consequence is a loss of function — by whole Sequence Ontology
  term, so `splice_donor_region_variant` does not count as `splice_donor`;
* the banding inside `run_analysis`, which puts each carried loss-of-function
  record in exactly one of ultra-rare, rare, frequency-unknown or common;
* the headline count and the other figures the report prints beside it;
* the refusal `run_analysis` raises when no record in the input carries a
  consequence annotation at all.

## Units

An allele frequency is a whole number of millionths on `Int`. The two cutoffs
are `DEFAULT_MAX_AF` (0.01 → 10,000 millionths) and `ULTRA_RARE_AF`
(0.001 → 1,000 millionths), exported by
`formal/scripts/export_rare_high_impact_variants.py`, which refuses to emit a
cutoff that is not a whole number of millionths rather than rounding a proof.
Both comparisons in the Python are strict `<` on the rare side
(`af >= max_af` is common, `af < ULTRA_RARE_AF` is ultra-rare), so the
inclusive/exclusive boundary is a one-line theorem in `Rules.lean`.

`none` is an absent frequency: no `AF_TGP`, `AF_EXAC`, `AF_ESP`, `gnomAD_AF`,
`AF_grpmax` or `gnomad_af` key carried a number. It is modelled as `none` rather
than as a large or small value because the whole point of the
`frequency_unknown` band is that an absent frequency is not a frequency. A
non-finite frequency has no `Int` counterpart and is refused by `_pop_af` before
this layer ever sees it; that refusal is carried by the skill's own tests, not
by a proof here.

## What is outside the model

VCF parsing, the sites-only refusal, the non-finite-frequency refusal, the
report text, `tables/results.csv`, the findings sort order and the
reproducibility bundle. Each is covered by the skill's own tests and recorded in
`formal/invariants/rare-high-impact-variants.json`.

## Why structure instead of strings

`_is_high_impact` intersects a set of strings, and `run_analysis` keys its
buckets by string. Lean's `String` functions do not reduce in the kernel, so the
model works on `Gt`, `Annotation` and `Band`, with the exact strings the Python
sees reached only through `gtText` and `annotationText`, which the JSON emitter
uses. The export script passes each of those strings through the real
`_carries_alt`, `_zygosity`, `_consequence_terms` and `_is_high_impact` and
records what they answer, so the classification in `Terms.lean` is the shipped
code's, not a retyping of it.
-/

namespace ClawBio.RareHighImpact

/-- One VCF record as the decision sees it: the genotype, the consequence
annotation, and the highest documented population frequency in millionths, or
`none` when no frequency key carried a number. -/
structure Variant where
  gt : Gt
  annotation : Annotation
  af : Option Int
  deriving DecidableEq, Repr

/-- The bucket `run_analysis` puts one record in. Exactly one per record: the
Python's `continue`s make the branches exclusive, and `bandsPartition` in
`Rules.lean` says so. -/
inductive Band where
  /-- `_carries_alt` is false: the sample does not carry the alternate allele. -/
  | notCarried
  /-- Carried, but the consequence is not a loss of function. -/
  | carriedNotHighImpact
  /-- Carried loss of function, documented frequency below `ULTRA_RARE_AF`. -/
  | ultraRare
  /-- Carried loss of function, documented frequency below the threshold but
      not below `ULTRA_RARE_AF`. -/
  | rare
  /-- Carried loss of function with no documented frequency at all. Absence of a
      frequency annotation is not evidence of rarity, so this band is reported
      separately and is not counted toward the headline number. -/
  | frequencyUnknown
  /-- Carried loss of function with a documented frequency at or above the
      threshold. -/
  | common
  deriving DecidableEq, Repr

def bandName : Band → String
  | Band.notCarried => "not_carried"
  | Band.carriedNotHighImpact => "carried_not_high_impact"
  | Band.ultraRare => "ultra_rare"
  | Band.rare => "rare"
  | Band.frequencyUnknown => "frequency_unknown"
  | Band.common => "common"

/-- The banding, with the rarity threshold as a parameter because `--max-af`
makes it one. `band` below fixes it at the shipped default. -/
def bandAt (maxAf : Int) (v : Variant) : Band :=
  if !carriesAlt v.gt then Band.notCarried
  else if !highImpact v.annotation then Band.carriedNotHighImpact
  else match v.af with
    | none => Band.frequencyUnknown
    | some af =>
      if af ≥ maxAf then Band.common
      else if af < ultraRareAf then Band.ultraRare
      else Band.rare

def band (v : Variant) : Band := bandAt defaultMaxAf v

/-- `rare_high_impact_count` counts exactly the two documented-rare bands. -/
def countedInHeadline : Band → Bool
  | Band.ultraRare => true
  | Band.rare => true
  | _ => false

/-- The figures `run_analysis` returns, in the order the report prints them. -/
structure Summary where
  processed : Nat
  carried : Nat
  annotatedCarried : Nat
  highImpactCarried : Nat
  headline : Nat
  ultraRare : Nat
  rare : Nat
  frequencyUnknown : Nat
  common : Nat
  deriving DecidableEq, Repr

def emptySummary : Summary := ⟨0, 0, 0, 0, 0, 0, 0, 0, 0⟩

/-- What the skill does with an input file. `refused` is `run_analysis` raising
`ValueError` because no record carries a consequence annotation, which the CLI
turns into a non-zero exit with a message rather than a count. -/
inductive Outcome where
  | refused
  | reported (s : Summary)
  deriving DecidableEq, Repr

/-- `annotated`, the gate's counter: records with any whole consequence term,
carried or not. -/
def annotatedCount (vs : List Variant) : Nat :=
  (vs.filter fun v => annotated v.annotation).length

def summaryAt (maxAf : Int) : List Variant → Summary
  | [] => emptySummary
  | v :: rest =>
    let s := summaryAt maxAf rest
    let b := bandAt maxAf v
    { processed := s.processed + 1
      carried := s.carried + (if carriesAlt v.gt then 1 else 0)
      annotatedCarried :=
        s.annotatedCarried + (if carriesAlt v.gt && annotated v.annotation then 1 else 0)
      highImpactCarried :=
        s.highImpactCarried + (if carriesAlt v.gt && highImpact v.annotation then 1 else 0)
      headline := s.headline + (if countedInHeadline b then 1 else 0)
      ultraRare := s.ultraRare + (if b == Band.ultraRare then 1 else 0)
      rare := s.rare + (if b == Band.rare then 1 else 0)
      frequencyUnknown := s.frequencyUnknown + (if b == Band.frequencyUnknown then 1 else 0)
      common := s.common + (if b == Band.common then 1 else 0) }

/-- `run_analysis`, including the refusal. An empty input is *not* refused: the
Python's guard is `if variants and not annotated`, so an annotated-looking file
with no records still reports nothing rather than erroring. -/
def analyseAt (maxAf : Int) (vs : List Variant) : Outcome :=
  if vs ≠ [] ∧ annotatedCount vs = 0 then Outcome.refused
  else Outcome.reported (summaryAt maxAf vs)

def analyse (vs : List Variant) : Outcome := analyseAt defaultMaxAf vs

/-! ## The input spaces

Two, pinned by `inputCount` and `inputsComplete` in `Rules.lean`. -/

/-- Allele frequencies in millionths: absent, then each cutoff and one millionth
either side, plus the ends of the range. Both cutoffs are strict, so one
millionth either side of each is where the banding can go wrong. -/
def afGrid : List (Option Int) :=
  [none, some 0, some 999, some 1000, some 1001, some 9999, some 10000, some 10001,
    some 500000, some 1000000]

/-- Every genotype against every annotation against every frequency. -/
def allVariants : List Variant :=
  allGts.flatMap fun g =>
    allAnnotations.flatMap fun a =>
      afGrid.map fun f => { gt := g, annotation := a, af := f }

/-- A record that is annotated and not carried. Put in front of the variant
under test in the conformance table so the input is never the "nothing is
annotated" refusal, and so the only thing the counts can come from is the
variant under test. -/
def sentinel : Variant :=
  { gt := Gt.homRef, annotation := Annotation.missense, af := none }

/-- One record per band, plus an unannotated one, to build pairs from. -/
def probeVariants : List Variant :=
  [{ gt := Gt.homRef, annotation := Annotation.nonsense, af := some 500 },
   { gt := Gt.het, annotation := Annotation.missense, af := some 500 },
   { gt := Gt.het, annotation := Annotation.nonsense, af := some 999 },
   { gt := Gt.het, annotation := Annotation.nonsense, af := some 1000 },
   { gt := Gt.homAlt, annotation := Annotation.nonsense, af := none },
   { gt := Gt.het, annotation := Annotation.stopGainedWithSpliceRegion, af := some 10000 },
   { gt := Gt.het, annotation := Annotation.absent, af := none }]

/-- Inputs the aggregation rules are checked on: the empty file, each single
record, and every ordered pair of the probe records. The aggregation theorems in
`Rules.lean` are proved for every list by induction; this is what the
conformance test replays. -/
def allVariantLists : List (List Variant) :=
  [[]] ++ allVariants.map (fun v => [v]) ++
    probeVariants.flatMap fun a => probeVariants.map fun b => [a, b]

end ClawBio.RareHighImpact
