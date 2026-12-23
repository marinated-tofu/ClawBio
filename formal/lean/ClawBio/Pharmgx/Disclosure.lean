import ClawBio.Chunks
import ClawBio.Pharmgx.Rules

/-!
# What the report must disclose

Split out of `Rules.lean` for memory alone, not for meaning. One module holding
every pharmgx rule was killed by the kernel's own memory use on a shared
machine; each of these builds on its own. Nothing is weakened: the input space
and every statement are unchanged.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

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
  by_chunks 32 55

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
  by_chunks 32 55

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
  by_chunks 32 55

end ClawBio.Pharmgx
