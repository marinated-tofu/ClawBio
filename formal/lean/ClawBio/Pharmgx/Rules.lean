import ClawBio.Pharmgx.Call

/-!
# The rules pharmgx-reporter keeps

Each theorem here holds for every gene and every alt-allele count vector:
1,744 inputs. These are not model checks. `decide` asks Lean's kernel to
evaluate the proposition, and what the kernel accepts is a proof term for
exactly the statement written down. `+kernel` only skips the elaborator's own
duplicate evaluation, which the coverage rule made expensive; the check that
counts is still the kernel's. No `native_decide`, so the compiler stays out of
the trusted base.

Three things keep that from being a hollow guarantee:

* `Call.lean` is checked against the real Python for every one of these inputs
  by `tests/formal/test_pharmgx_conformance.py`, so the subject of these
  proofs is the shipped behaviour and not a convenient idealisation.
* `inputsComplete` pins the input space down, so narrowing what "every input"
  means would have to break a theorem first.
* `Dpyd.lean` proves the DPYD claim for any number of variant alleles, past
  anything an enumeration can reach.

Out of scope: genotype strings that are not plain ref/alt calls (no-calls such
as `--`, strand flips, tri-allelic sites). The model works on copy counts, so
it says nothing about those.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000
-- The coverage rule enumerates every genotype of the ungenotyped SNPs, so the
-- kernel does more work per input than it did before the fix.
set_option maxHeartbeats 4000000

/-- The input space is every gene with every count vector of its own length:
four choices per SNP, so `4 ^ k` for a gene with k SNPs. -/
theorem inputsComplete :
    allInputs.length = (genes.map (fun g => 4 ^ g.variants.length)).sum := by
  decide +kernel

theorem inputCount : allInputs.length = 1744 := by decide +kernel

/-- Every count vector has one entry per variant, so no gene is checked on a
vector that silently ignores one of its SNPs. -/
theorem callsMatchVariants :
    allInputs.all (fun (g, calls) => calls.length == g.variants.length) = true := by
  decide +kernel

/-- A fully genotyped input: every SNP is on the chip. -/
def fullyTested (calls : Calls) : Bool := calls.all Option.isSome

/-- Whether the report declined to call a phenotype. -/
def isIndeterminate : Phenotype → Bool
  | Phenotype.called _ => false
  | Phenotype.unmapped => false
  | _ => true

/-- **1. Every fully genotyped result maps to a phenotype in the gene's table.**
Nothing falls through to Python's `Unknown (unmapped diplotype: ...)`. -/
theorem fullyTestedIsMapped :
    allInputs.all (fun (g, calls) =>
      !fullyTested calls || (call g calls).phenotype != Phenotype.unmapped) = true := by
  decide +kernel

/-- **2. A detected no-function allele never reports normal metabolism.** -/
theorem noFunctionIsNeverNormal :
    allInputs.all (fun (g, calls) =>
      !fullyTested calls
        || !(detected g calls).any (fun h => h.effect == Effect.noFunction)
        || (call g calls).phenotype != Phenotype.called "Normal Metabolizer") = true := by
  decide +kernel

/-- How many no-function copies an input carries. -/
def noFunctionCopies (g : Gene) (calls : Calls) : Nat :=
  ((detected g calls).filter (fun h => h.effect == Effect.noFunction)).foldl
    (fun acc h => acc + h.copies) 0

/-- **3. Two no-function alleles are always a poor metabolizer**, whichever
variants carry them. This is the rule the DPYD under-call in PR #499 broke.
CYP3A5 spells the same tier "CYP3A5 Non-expressor". -/
theorem twoNoFunctionAllelesArePoor :
    allInputs.all (fun (g, calls) =>
      !fullyTested calls
        || noFunctionCopies g calls < 2
        || isIndeterminate (call g calls).phenotype
        || (call g calls).phenotype ==
             Phenotype.called (if g.name == "CYP3A5" then "CYP3A5 Non-expressor"
                               else "Poor Metabolizer")) = true := by
  decide +kernel

/-- Keep the two smallest values seen, starting from a pair. Written as a fold
rather than with `List.mergeSort` because Lean's sort is defined by
well-founded recursion and so does not reduce in the kernel, which the proofs
below need. For a list and a starting pair it returns the two smallest of the
list together with that pair, which is what taking the head of a sorted list
would give. -/
def twoSmallest (xs : List Nat) (init : Nat × Nat) : Nat × Nat :=
  xs.foldl (fun (a, b) x => if x < a then (x, a) else if x < b then (a, x) else (a, b)) init

/-- CPIC's DPYD activity score in half units, so it stays on `Nat`:
no function 0, decreased function 1, normal 2. Two normal copies are the
baseline a diplotype starts from, and each variant allele replaces one. -/
def dpydScore (g : Gene) (calls : Calls) : Nat :=
  let variantCopies :=
    (detected g calls).flatMap fun h =>
      List.replicate h.copies (if h.effect == Effect.noFunction then 0 else 1)
  let (a, b) := twoSmallest variantCopies (2, 2)
  a + b

def dpydExpected (score : Nat) : Phenotype :=
  if score ≤ 1 then Phenotype.called "Poor Metabolizer"
  else if score ≤ 3 then Phenotype.called "Intermediate Metabolizer"
  else Phenotype.called "Normal Metabolizer"

/-- **4. DPYD matches CPIC's activity score** with the two lowest-function
alleles presumed in trans, which is CPIC's rule for unphased data and what
PR #499 established. `Dpyd.lean` proves what this rests on for any number of
variant alleles. -/
theorem dpydFollowsCpic :
    allInputs.all (fun (g, calls) =>
      g.kind != Kind.dpyd
        || !fullyTested calls
        || (call g calls).phenotype == dpydExpected (dpydScore g calls)) = true := by
  decide +kernel

/-- **5. A call names two alleles or says why it cannot.** Every result is a
pair of allele names, or one of the explicit "cannot tell" outcomes. -/
theorem everyResultIsNamedOrDeclined :
    allInputs.all (fun (g, calls) =>
      match (call g calls).diplotype with
      | Diplotype.alleles a1 a2 _ _ => a1 != "" && a2 != ""
      | _ => isIndeterminate (call g calls).phenotype) = true := by
  decide +kernel

/-- **6. The diplotype and the phenotype never disagree about whether a call
was made.** A structured diplotype that names two alleles and a phenotype that
declined to call, or the reverse, would be a report that contradicts itself. -/
theorem diplotypeAndPhenotypeAgree :
    allInputs.all (fun (g, calls) =>
      let r := call g calls
      match r.diplotype with
      | Diplotype.alleles _ _ _ none => !isIndeterminate r.phenotype
      | Diplotype.notTested => r.phenotype == Phenotype.notGenotyped
      | Diplotype.phaseAmbiguity _ => isIndeterminate r.phenotype
      | Diplotype.alleles _ _ _ (some _) => true) = true := by
  decide +kernel

/-! ## What the fixes added

Rules 7 to 9 are the three findings of the first pass, restated as rules and
proved. Each was a real defect in `pharmgx_reporter.py`, each is fixed, and
`Findings.lean` keeps the original counterexamples as regression witnesses. -/

/-- Detected variant alleles the report neither names nor counts. -/
def undisclosedAlleles (g : Gene) (calls : Calls) : List String :=
  match (call g calls).diplotype with
  | Diplotype.alleles a1 a2 dropped _ =>
    if dropped > 0 then []
    else (detected g calls).filterMap fun h =>
      if h.allele == a1 || h.allele == a2 then none else some h.allele
  | _ => []

/-- **7. A detected variant allele is never dropped in silence.** Two slots
cannot hold three alleles, so some patients do carry more than the diplotype
names. The rule is that the report says so: either every detected allele is
named, or the diplotype carries a `(+n more variant allele)` count. Before the
fix a homozygous CYP2D6 `*10`/`*41` patient was reported `*2/*2`, Normal
Metabolizer, with both decreased-function alleles gone from the page. -/
theorem noAlleleIsDroppedInSilence :
    allInputs.all (fun (g, calls) => (undisclosedAlleles g calls).isEmpty) = true := by
  decide +kernel

/-- The two allele copies the call kept, and the ones it could not hold. -/
def keptAndDropped (g : Gene) (calls : Calls) : List (String × Effect) × List (String × Effect) :=
  let ranked := byFunction (copiesOf (detected g calls))
  (ranked.take 2, ranked.drop 2)

/-- **8. A dropped copy never has less function than a kept one.** Which two of
three or more alleles reach the report decides the phenotype, so the choice is
the clinical content of the drop. Ranking by function means the pair that is
reported is the worst case the patient could be in. -/
theorem droppedCopiesAreNeverTheWorst :
    allInputs.all (fun (g, calls) =>
      let (kept, dropped) := keptAndDropped g calls
      dropped.all fun d => kept.all fun k => effectRank k.2 ≤ effectRank d.2) = true := by
  decide +kernel

/-- **8b. The pair on the page is that pair.** Rule 8 is about the ranking;
this ties the ranking to the two names the report actually prints, in either
order, for every input that detected at least two variant copies. Without it
the ranking could be computed and then ignored. -/
theorem reportedPairIsTheRankedPair :
    allInputs.all (fun (g, calls) =>
      match (call g calls).diplotype, (keptAndDropped g calls).1 with
      | Diplotype.alleles a1 a2 _ _, [(k1, _), (k2, _)] =>
        (a1 == k1 && a2 == k2) || (a1 == k2 && a2 == k1)
      | _, _ => true) = true := by
  decide +kernel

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
  decide +kernel

/-- **10. Case matters nowhere.** A lower-case genotype used to lose every
variant, because `call_diplotype` counted the alt base in the genotype string
without upper-casing either. That one is outside this model, which works on
copy counts rather than letters; it is pinned by the Hypothesis property
`test_lowercase_genotypes_match_uppercase` in
`skills/pharmgx-reporter/tests/test_pharmgx_properties.py`, which was a strict
xfail until the fix landed. Recorded here so the set of findings and the set of
rules can be read side by side. -/
theorem allFindingsAreCoveredHere : True := trivial

end ClawBio.Pharmgx
