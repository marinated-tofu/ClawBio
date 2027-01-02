import ClawBio.GwasHarmonize.Alleles

/-!
# GWAS summary-statistic harmonization, in Lean

A mirror of the decision layer of `gwas-sumstats-harmonize`:

* `classify_alignment`, which says how a summary row's `(EA, NEA)` relates to a
  reference `(REF, ALT)`: aligned, swapped, strand-flipped, strand-flipped and
  swapped, palindromic — or a mismatch, which cannot be resolved at all;
* `resolve_palindromic`, which is the *only* thing allowed to decide a
  palindromic site, and decides it from the effect-allele frequency and the
  reference ALT frequency rather than from the alleles;
* the operation `align_reference.align` then applies — reverse-complement the
  alleles, swap them, negate BETA, take `1 - EAF` — and the reason it records
  when it drops a row instead.

All three live in
`skills/gwas-sumstats-harmonize/workflow/scripts/lib/harmonize_lib.py` and
`workflow/scripts/align_reference.py`.

## Why this decision is worth proving

A wrong answer here negates BETA. A negated BETA inverts the direction of a
published association: the allele that raises risk is reported as protective.
Nothing downstream can detect it, because a harmonized file is exactly the file
a correctly harmonized cohort would produce.

## Units

An allele frequency is a whole number of thousandths on `Int`, and BETA is a
whole number of thousandths of a log-odds unit. `none` is an absent frequency —
the column was empty or held a missing token — which is a different thing from
a frequency of zero, and the ambiguity band treats it as such. The band edges
are `PALINDROMIC_BAND`, exported in thousandths by
`formal/scripts/export_gwas_sumstats_harmonize.py`, which refuses to emit an
edge that is not a whole number of thousandths rather than rounding a proof.

## What is outside the model

Column detection, the p-value and standard-error conversions, `lambda_gc`, the
QC filter's own drops, the reference file's CHR:BP index, the report and the
reproducibility bundle. A non-finite frequency has no `Int` counterpart and is
turned into `none` by `to_float` before this layer sees it; that conversion is
carried by the skill's own tests. Each is recorded in
`formal/invariants/gwas-sumstats-harmonize.json`.

## Why structure instead of strings

`classify_alignment` compares allele strings and returns a string, and
`complement` reverses one. Lean's `String` functions do not reduce in the
kernel, so the model works on `Allele` and `Case`, with the strings the Python
sees reached only through `alleleText`, which the JSON emitter uses. The export
script passes every modelled allele through the real `complement` and every pair
through the real `is_palindromic`, so the allele facts in `Alleles.lean` are the
shipped code's answers rather than a retyping of them.
-/

namespace ClawBio.GwasHarmonize

/-- How `(EA, NEA)` relates to a reference `(REF, ALT)`, with `EA` expected to be
the ALT. `palindromic` is not an answer: it is the refusal to answer from the
alleles, handed on to `resolvePalindromic`. -/
inductive Case where
  /-- `EA/NEA = ALT/REF`: nothing to do. -/
  | aligned
  /-- `EA/NEA = REF/ALT`: swap the alleles, negate BETA, take `1 - EAF`. -/
  | swapped
  /-- `revcomp(EA/NEA) = ALT/REF`: reverse-complement the alleles. -/
  | strandFlipped
  /-- `revcomp(EA/NEA) = REF/ALT`: reverse-complement, then swap. -/
  | strandFlippedSwapped
  /-- The pair is its own reverse complement, so the alleles cannot decide. -/
  | palindromic
  /-- The pair is not the reference's pair on either strand. -/
  | mismatch
  deriving DecidableEq, Repr

def caseName : Case → String
  | Case.aligned => "aligned"
  | Case.swapped => "swapped"
  | Case.strandFlipped => "strand_flipped"
  | Case.strandFlippedSwapped => "strand_flipped_swapped"
  | Case.palindromic => "palindromic"
  | Case.mismatch => "mismatch"

/-- The four cases that name an operation, as against the two that name a
refusal. `case.startswith("strand_flipped")` and `case.endswith("swapped")` in
the Python are these two predicates. -/
def isDefinite : Case → Bool
  | Case.aligned => true
  | Case.swapped => true
  | Case.strandFlipped => true
  | Case.strandFlippedSwapped => true
  | _ => false

def flipsStrand : Case → Bool
  | Case.strandFlipped => true
  | Case.strandFlippedSwapped => true
  | _ => false

def swapsAlleles : Case → Bool
  | Case.swapped => true
  | Case.strandFlippedSwapped => true
  | _ => false

/-- `{ea, nea} == {ref, alt}`: the same unordered pair of alleles. -/
def samePair (ea nea ref alt : Allele) : Bool :=
  (ea == ref && nea == alt) || (ea == alt && nea == ref)

/-- `classify_alignment`. The palindromic test comes first, which is the whole
point: a pair that is its own reverse complement matches the reference both ways
round, and answering from the alleles would pick one of them. -/
def classifyAlignment (ea nea ref alt : Allele) : Case :=
  if isPalindromic ea nea then
    (if samePair ea nea ref alt then Case.palindromic else Case.mismatch)
  else if ea == alt && nea == ref then Case.aligned
  else if ea == ref && nea == alt then Case.swapped
  else if revComp ea == alt && revComp nea == ref then Case.strandFlipped
  else if revComp ea == ref && revComp nea == alt then Case.strandFlippedSwapped
  else Case.mismatch

/-- A frequency is too close to one half to mean anything: `lo <= f <= hi`, the
band closed at both edges as the Python writes it. An absent frequency is
useless for a different reason and is handled separately. -/
def insideBand (f : Int) : Bool := decide (bandLo ≤ f) && decide (f ≤ bandHi)

/-- The operation a resolved palindromic site needs, from two facts: whether the
frequencies say the reported effect allele is the reference ALT, and whether it
is spelled as the ALT. The four combinations are the Python's two nested
branches. -/
def resolvedCase (eaIsAlt spelledAsAlt : Bool) : Case :=
  match spelledAsAlt, eaIsAlt with
  | true, true => Case.aligned
  | true, false => Case.strandFlippedSwapped
  | false, true => Case.strandFlipped
  | false, false => Case.swapped

/-- `resolve_palindromic`. `nea` is taken and not read, as in the Python, whose
caller passes it. `none` is the refusal: the strand cannot be decided, and the
row is dropped rather than guessed at. -/
def resolvePalindromic (ea _nea : Allele) (eaf : Option Int) (_ref alt : Allele)
    (af : Option Int) : Option Case :=
  match eaf, af with
  | some e, some a =>
    if insideBand e || insideBand a then none
    else some (resolvedCase (decide (e > freqOne / 2) == decide (a > freqOne / 2)) (ea == alt))
  | _, _ => none

/-! ## The row, the reference, and the operation -/

/-- One summary-statistic row as the alignment sees it. -/
structure Row where
  ea : Allele
  nea : Allele
  /-- Effect-allele frequency in thousandths; `none` when the column was empty. -/
  eaf : Option Int
  /-- The effect size in thousandths of a log-odds unit. -/
  beta : Int
  deriving DecidableEq, Repr

/-- One reference row at the variant's position: `REF`, `ALT`, and the ALT
frequency in thousandths (`none` when the reference carries no `AF` column). -/
structure RefAllele where
  ref : Allele
  alt : Allele
  af : Option Int
  deriving DecidableEq, Repr

/-- The operation `align` applies for a case: reverse-complement the alleles if
the case flips the strand, then swap them if it swaps — negating BETA and taking
`1 - EAF` with the swap, because after a swap the effect is reported for the
other allele. The order is the Python's. -/
def applyCase (c : Case) (r : Row) : Row :=
  let flipped : Row :=
    if flipsStrand c then { r with ea := revComp r.ea, nea := revComp r.nea } else r
  if swapsAlleles c then
    { ea := flipped.nea, nea := flipped.ea, beta := -flipped.beta,
      eaf := match flipped.eaf with | none => none | some e => some (freqOne - e) }
  else flipped

/-- What the alignment stage does with one row. -/
inductive Outcome where
  /-- No reference row at this position, and `--drop-unmatched` (the default). -/
  | droppedNotInReference
  /-- No reference row at this position, kept as reported under
      `--keep-unmatched`: the one row that leaves the stage unaligned, and it is
      counted and reported as `not_in_reference`. -/
  | keptUnaligned (r : Row)
  /-- The pair is not the reference's pair on either strand. -/
  | droppedMismatch
  /-- Palindromic, and no frequency could decide the strand. -/
  | droppedPalindromicUnresolved
  /-- Aligned by `op` against `cand`, giving `r`; `filled` records that the EAF
      was empty and was taken from the reference *after* the alignment. -/
  | aligned (op : Case) (cand : RefAllele) (r : Row) (filled : Bool)
  deriving DecidableEq, Repr

/-- The loop of `align`, with the `unresolved` accumulator that decides which
reason a dropped row is counted under. -/
def alignAgainst (r : Row) (unresolved : Bool) : List RefAllele → Outcome
  | [] => if unresolved then Outcome.droppedPalindromicUnresolved else Outcome.droppedMismatch
  | c :: rest =>
    let classified := classifyAlignment r.ea r.nea c.ref c.alt
    let resolved : Option Case :=
      if classified == Case.palindromic then
        resolvePalindromic r.ea r.nea r.eaf c.ref c.alt c.af
      else if classified == Case.mismatch then none
      else some classified
    match resolved with
    | none =>
      alignAgainst r (unresolved || classified == Case.palindromic) rest
    | some op =>
      let out := applyCase op r
      let filled := out.eaf == none && c.af != none
      Outcome.aligned op c (if filled then { out with eaf := c.af } else out) filled

/-- `align`, with the not-in-reference branch of `align_reference.main` in front
of it. -/
def alignRow (dropUnmatched : Bool) (r : Row) (cands : List RefAllele) : Outcome :=
  match cands with
  | [] => if dropUnmatched then Outcome.droppedNotInReference else Outcome.keptUnaligned r
  | _ => alignAgainst r false cands

/-- Whether an outcome leaves a row in the harmonized file. -/
def isKept : Outcome → Bool
  | Outcome.keptUnaligned _ => true
  | Outcome.aligned _ _ _ _ => true
  | _ => false

/-- The reason a dropped row is counted under, for the report's `dropped` table.
Every outcome that is not kept names one. -/
def dropReason : Outcome → Option String
  | Outcome.droppedNotInReference => some "not_in_reference"
  | Outcome.droppedMismatch => some "allele_mismatch"
  | Outcome.droppedPalindromicUnresolved => some "palindromic_unresolved"
  | _ => none

/-! ## The input spaces

Three, pinned by `inputCount` and `inputsComplete` in `Rules.lean`. -/

/-- Every ordered quadruple of modelled alleles: `EA`, `NEA`, `REF`, `ALT`. -/
def allQuadruples : List (Allele × Allele × Allele × Allele) :=
  allAlleles.flatMap fun ea =>
    allAlleles.flatMap fun nea =>
      allAlleles.flatMap fun ref =>
        allAlleles.map fun alt => (ea, nea, ref, alt)

/-- The quadruples `classifyAlignment` hands on to the frequency. -/
def palindromicQuadruples : List (Allele × Allele × Allele × Allele) :=
  allQuadruples.filter fun q => classifyAlignment q.1 q.2.1 q.2.2.1 q.2.2.2 == Case.palindromic

/-- Frequencies in thousandths: absent, both band edges and one thousandth
either side of each, the exact middle, and both ends of the range. -/
def freqGrid : List (Option Int) :=
  [none, some 0, some 399, some 400, some 401, some 500, some 599, some 600, some 601,
    some 1000]

/-- Every palindromic quadruple against every pair of frequencies. -/
def allResolutionInputs :
    List ((Allele × Allele × Allele × Allele) × Option Int × Option Int) :=
  palindromicQuadruples.flatMap fun q =>
    freqGrid.flatMap fun eaf => freqGrid.map fun af => (q, eaf, af)

/-- One row probe per relation the classifier can find, plus the palindromic
cases only a frequency can decide, plus a row with no EAF to fill and an indel,
which is not palindromic. -/
def rowProbes : List Row :=
  [{ ea := Allele.G, nea := Allele.A, eaf := some 300, beta := 250 },
   { ea := Allele.A, nea := Allele.G, eaf := some 300, beta := 250 },
   { ea := Allele.C, nea := Allele.T, eaf := some 300, beta := 250 },
   { ea := Allele.A, nea := Allele.T, eaf := some 300, beta := 250 },
   { ea := Allele.A, nea := Allele.T, eaf := some 500, beta := 250 },
   { ea := Allele.A, nea := Allele.T, eaf := none, beta := 250 },
   { ea := Allele.AG, nea := Allele.CT, eaf := some 300, beta := 250 },
   { ea := Allele.AG, nea := Allele.CT, eaf := none, beta := 250 },
   { ea := Allele.G, nea := Allele.A, eaf := none, beta := 250 },
   { ea := Allele.AT, nea := Allele.A, eaf := some 300, beta := 250 }]

/-- The reference rows a position can carry, as `load_reference` groups them:
none at all, one, and two where the first does not settle the row. -/
def candidateProbes : List (List RefAllele) :=
  [[],
   [{ ref := Allele.A, alt := Allele.G, af := some 300 }],
   [{ ref := Allele.A, alt := Allele.T, af := some 300 }],
   [{ ref := Allele.A, alt := Allele.T, af := some 500 }],
   [{ ref := Allele.AG, alt := Allele.CT, af := some 300 }],
   [{ ref := Allele.A, alt := Allele.C, af := some 300 }],
   [{ ref := Allele.A, alt := Allele.C, af := some 300 },
    { ref := Allele.A, alt := Allele.G, af := some 300 }],
   [{ ref := Allele.A, alt := Allele.T, af := none },
    { ref := Allele.A, alt := Allele.G, af := some 300 }]]

/-- Every row probe against every candidate list, with and without
`--keep-unmatched`. -/
def allAlignmentInputs : List (Bool × Row × List RefAllele) :=
  [true, false].flatMap fun dropUnmatched =>
    rowProbes.flatMap fun r => candidateProbes.map fun cs => (dropUnmatched, r, cs)

end ClawBio.GwasHarmonize
