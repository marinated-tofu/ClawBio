import ClawBio.GenomeCompare.Reference

/-!
# Identity by state and the relationship claim, in Lean

A mirror of the decision layer of
`skills/genome-compare/genome_compare.py`:

* `_ibs_at_site`, which turns two genotype calls into a count of shared alleles,
  with a branch for the haploid calls 23andMe reports on X, Y and MT;
* the aggregation `compute_ibs` performs over the overlapping rsIDs;
* `_interpret_ibs`, which places the resulting fraction on `IBS_REFERENCE` and
  names a family relationship — the output a person acts on;
* `_count_alt_alleles`, which resolves a genotype to an alt-allele dosage of 0,
  1 or 2 against a ref/alt annotation, with a complement fallback for calls
  reported on the minus strand and a refusal at palindromic sites.

## Units

An IBS score is a fraction, and the model never divides. A site contributes a
whole count of shared alleles, 0 to 2, on `Int`; a reference value is a whole
number of ten-thousandths, as `Reference.lean` exports it; and the comparison
`score ≥ reference` is written as

    total_ibs * 10000 ≥ 2 * n_overlap * reference

which is the same inequality with the division cleared, and which the kernel can
settle. `formal/scripts/export_genome_compare.py` refuses to emit a table whose
values are not whole ten-thousandths, so a new row cannot silently be rounded
into a proof.

## What is outside the model

**`estimate_ancestry` is not modelled.** The EM admixture estimate is float
throughout — logarithms, a log-sum-exp normalisation, a convergence test at
`atol=1e-7` — and has no exact integer counterpart, in the way
`estimate_percentile` has none in the gwas-prs model. Nothing in this directory
says anything about the continental proportions it reports.
`formal/audits/clinical-variant-skills.md` finding 3 records a live, unfixed
defect in exactly that estimate: on the real Corpas genome bundled with this
repository it reports AFR 28.8% / EAS 14.4% / EUR 54.9% from 47 AIMs with no
interval, against his own 23andMe report of European 97.7% / African 0.3%
printed in the same document. That finding needs research into the AIM panel and
the likelihood model, not a patch, and it is deliberately left alone here. It is
carried in `formal/invariants/genome-compare.json` as `broken`.

Also outside: file parsing, per-chromosome bookkeeping, the figures, the report
text and the reproducibility bundle, all of which carry no decision.

## Why structure instead of strings

`_interpret_ibs` returns an interpolated sentence and `_count_alt_alleles`
compares single-character strings. Lean's `String` functions do not reduce in
the kernel, so the model answers with `Interpretation`, `Base` and `Geno`, and
the exact strings the Python prints are reached only through
`relationshipName`, which the JSON emitter uses.
`tests/formal/test_genome_compare_conformance.py` replays every input through
the real Python and requires every field of the decision to match.

## Ploidy

A 23andMe call is one or two characters. The parser
(`clawbio/common/parsers.parse_23andme`) strips `-`, so a half no-call `A-`
arrives as the single character `A` and is indistinguishable from a genuine
haploid X call. `ibsAtSite` therefore answers `none` — not comparable — when one
call is haploid and the other diploid, rather than scoring the site 0. A
genotype with no alleles at all is unreachable through the parser, which drops
an empty call, so `Geno` has no empty constructor; the `len < 2` branch it would
take is the same `none`.
-/

namespace ClawBio.GenomeCompare

/-- A nucleotide. The 23andMe indel codes `D` and `I` are out of the model:
`_ibs_at_site` matches them symbol by symbol exactly as it matches a base, and
`_count_alt_alleles` has no complement for them, so they take the refusal
branch. -/
inductive Base where
  | a
  | c
  | g
  | t
  deriving DecidableEq, Repr

def allBases : List Base := [Base.a, Base.c, Base.g, Base.t]

def baseName : Base → String
  | Base.a => "A"
  | Base.c => "C"
  | Base.g => "G"
  | Base.t => "T"

/-- `complement` in `_count_alt_alleles`. -/
def complement : Base → Base
  | Base.a => Base.t
  | Base.t => Base.a
  | Base.c => Base.g
  | Base.g => Base.c

/-- One genotype call: one character, or two. -/
inductive Geno where
  | haploid (x : Base)
  | diploid (x y : Base)
  deriving DecidableEq, Repr

def allGenos : List Geno :=
  allBases.map Geno.haploid ++
    allBases.flatMap fun x => allBases.map fun y => Geno.diploid x y

def genoName : Geno → String
  | Geno.haploid x => baseName x
  | Geno.diploid x y => baseName x ++ baseName y

/-- `_ibs_at_site`'s multiset match, written as the Python performs it: walk
the second call's alleles, and for each one that is still in a working copy of
the first call's alleles, remove one occurrence and count it. -/
def matchCount (a₁ a₂ b₁ b₂ : Base) : Int :=
  let step : (List Base × Int) → Base → (List Base × Int) :=
    fun p b => if p.1.contains b then (p.1.erase b, p.2 + 1) else p
  ([b₁, b₂].foldl step ([a₁, a₂], 0)).2

/-- `_ibs_at_site`. `none` is "these two calls cannot be compared": one is
haploid and the other diploid, so there is no count of shared alleles out of two
to report. Scoring such a site 0 claims the two genomes share nothing at it,
which is a mismatch read off a ploidy disagreement rather than off the alleles.
`compute_ibs` drops a `none` site and does not count it in `n_overlap`. -/
def ibsAtSite : Geno → Geno → Option Int
  | Geno.haploid x, Geno.haploid y => some (if x = y then 2 else 0)
  | Geno.diploid a₁ a₂, Geno.diploid b₁ b₂ => some (matchCount a₁ a₂ b₁ b₂)
  | _, _ => none

/-- One overlapping rsID: the call each file makes at it. -/
abbrev Site := Geno × Geno

def comparable (s : Site) : Bool := (ibsAtSite s.1 s.2).isSome

def siteIbs (s : Site) : Int := (ibsAtSite s.1 s.2).getD 0

/-- `n_overlap`: shared rsIDs that could be compared. -/
def nComparable (ss : List Site) : Nat := (ss.filter comparable).length

/-- `total_ibs`: shared alleles summed over the comparable sites. -/
def totalIbs (ss : List Site) : Int := ((ss.filter comparable).map siteIbs).sum

/-- `n_concordant`: comparable sites where both calls are identical by state. -/
def nConcordant (ss : List Site) : Nat :=
  (ss.filter fun s => ibsAtSite s.1 s.2 == some 2).length

/-! ## Placing the fraction on the reference table

`_interpret_ibs` walks `IBS_REFERENCE` from the top and stops at the first row
the score reaches. Division is cleared: `total / (2n) ≥ v / 10000` is
`total * 10000 ≥ 2n * v` for `n > 0`, and for `n = 0` the walk is never reached
because no site count below `minSites` names anything. -/

/-- `score >= ref["ibs"]`, with no division. -/
def atLeast (total : Int) (n : Nat) (v : Int) : Bool := decide (total * 10000 ≥ 2 * (n : Int) * v)

/-- What `_interpret_ibs` answers, as a structure rather than a sentence.

`insufficientSites` is the refusal: there is no score, or fewer comparable sites
than `minSites`. `consistentWith` is the top row, reached only by a score at or
above 1.0000. `between` names the row reached and the row above it, in that
order. `belowTable` is the fall-through under the last row, which the Python
reports as "suggesting distant or cross-continental ancestry". -/
inductive Interpretation where
  | insufficientSites
  | consistentWith (r : Relationship)
  | between (lower upper : Relationship)
  | belowTable (last : Relationship)
  deriving DecidableEq, Repr

/-- The descending walk over `IBS_REFERENCE`, carrying the row above. -/
def walk (total : Int) (n : Nat) : Option Relationship → List (Relationship × Int) → Interpretation
  | _, [] =>
    match refTable.getLast? with
    | some (last, _) => Interpretation.belowTable last
    | none => Interpretation.insufficientSites
  | prev, (rel, v) :: rest =>
    if atLeast total n v then
      match prev with
      | none => Interpretation.consistentWith rel
      | some p => Interpretation.between rel p
    else walk total n (some rel) rest

/-- `_interpret_ibs`, including the site-count gate. -/
def interpret (total : Int) (n : Nat) : Interpretation :=
  if n < minSites then Interpretation.insufficientSites
  else walk total n none refTable

/-- Whether the interpretation names a relationship at all. -/
def namesRelationship : Interpretation → Bool
  | Interpretation.insufficientSites => false
  | _ => true

/-- The relationship a reader would act on, if any: the row the score reached.
`belowTable` names the last row only to say the score is under it, so it is not
a relationship claim about this pair and is reported as such. -/
def claimedRelationship : Interpretation → Option Relationship
  | Interpretation.insufficientSites => none
  | Interpretation.consistentWith r => some r
  | Interpretation.between lower _ => some lower
  | Interpretation.belowTable _ => none

/-- The whole decision for a pair of genomes, over their overlapping sites. -/
def report (ss : List Site) : Interpretation := interpret (totalIbs ss) (nComparable ss)

/-! ## `_count_alt_alleles` -/

/-- How many of a diploid call's two alleles are `x`. -/
def countIn (x y b : Base) : Int := (if x = b then 1 else 0) + (if y = b then 1 else 0)

/-- `_count_alt_alleles`. `none` is "cannot resolve": a haploid call (the
`len(geno) < 2` branch), a palindromic site, or a call whose two alleles do not
both belong to one strand reading of the site. -/
def countAlt (g : Geno) (refB altB : Base) : Option Int :=
  match g with
  | Geno.haploid _ => none
  | Geno.diploid x y =>
    if complement refB = altB then none
    else if countIn x y altB + countIn x y refB = 2 then some (countIn x y altB)
    else if countIn x y (complement altB) + countIn x y (complement refB) = 2 then
      some (countIn x y (complement altB))
    else none

/-- Whether the site is palindromic: `complement[ref] == alt`, which no genotype
can place on a strand. -/
def palindromic (refB altB : Base) : Bool := decide (complement refB = altB)

/-- Whether both of a call's alleles belong to this reading of the site. -/
def onStrand (g : Geno) (refB altB : Base) : Bool :=
  match g with
  | Geno.haploid _ => false
  | Geno.diploid x y => (x == refB || x == altB) && (y == refB || y == altB)

/-! ## The input spaces

Three, because the skill has three decisions and they take different inputs.
Sizes are pinned by `inputCount` and `inputsComplete` in `Rules.lean`. -/

/-- Every ordered pair of calls: the 256 diploid-diploid pairs, the 16
haploid-haploid pairs, and the 128 mixed pairs. -/
def allGenoPairs : List Site :=
  allGenos.flatMap fun a => allGenos.map fun b => (a, b)

/-- Every ref/alt annotation the model covers: ordered pairs of distinct bases,
which is the twelve a biallelic SNV can carry. -/
def refAltPairs : List (Base × Base) :=
  allBases.flatMap fun r => allBases.filterMap fun alt => if r = alt then none else some (r, alt)

/-- Every diploid call against every ref/alt pair. -/
def allCountInputs : List (Geno × Base × Base) :=
  (allGenos.filter fun g => match g with
                            | Geno.diploid _ _ => true
                            | Geno.haploid _ => false).flatMap fun g =>
    refAltPairs.map fun p => (g, p.1, p.2)

/-- Every reference value and one ten-thousandth either side, plus zero. -/
def scoreGrid : List Int :=
  refTable.flatMap (fun p => [p.2 - 1, p.2, p.2 + 1]) ++ [0]

/-- Site counts either side of `minSites`, plus none and one. -/
def siteGrid : List Nat := [0, 1, minSites - 1, minSites, minSites + 1]

/-- Every (total, sites) pair a genome comparison could actually produce: a
total of shared alleles cannot be negative and cannot exceed two per site. At
exactly `minSites` sites a total of `v` is a score of `v` ten-thousandths, which
is why the boundary rules are checked there. -/
def allInterpretInputs : List (Int × Nat) :=
  (siteGrid.flatMap fun n => scoreGrid.map fun s => (s, n)).filter
    fun p => decide (0 ≤ p.1) && decide (p.1 ≤ 2 * (p.2 : Int))

/-- The subspace where a total is a score: `minSites` sites, so `total = v`
means exactly `v` ten-thousandths. -/
def boundaryInputs : List (Int × Nat) :=
  allInterpretInputs.filter fun p => p.2 == minSites

/-- Site lists the aggregation rules are checked on: no overlap at all, and
each single overlapping site. The aggregation theorems in `Rules.lean` are
proved for every list by induction; this is what the conformance test replays. -/
def allSiteLists : List (List Site) := [] :: allGenoPairs.map fun s => [s]

/-! ## Rendering, used only by the JSON emitter -/

def ibsJson : Option Int → String
  | none => "null"
  | some n => toString n

def interpretationJson : Interpretation → String
  | Interpretation.insufficientSites => "{\"kind\": \"insufficient_sites\"}"
  | Interpretation.consistentWith r =>
    "{\"kind\": \"consistent_with\", \"relationship\": \"" ++ relationshipName r ++ "\"}"
  | Interpretation.between lower upper =>
    "{\"kind\": \"between\", \"lower\": \"" ++ relationshipName lower ++
      "\", \"upper\": \"" ++ relationshipName upper ++ "\"}"
  | Interpretation.belowTable last =>
    "{\"kind\": \"below_table\", \"relationship\": \"" ++ relationshipName last ++ "\"}"

end ClawBio.GenomeCompare
