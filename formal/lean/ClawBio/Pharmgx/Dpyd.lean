import ClawBio.Pharmgx.Rules

/-!
# Why the DPYD call never under-calls

`Rules.lean` proves DPYD matches CPIC's activity score on all 256 of its
enumerated inputs. Those carry at most four variant alleles, one per SNP in
today's table, so they say nothing about a patient carrying more. This file
goes past that bound.

CPIC's rule for unphased data is that two different decreased or no-function
variants are presumed to be on different gene copies, so `call_diplotype`
keeps the two lowest-function alleles it sees. The claim is that doing so can
only over-call severity, never under-call it: whatever the true phase, the
reported phenotype is at least as severe as the truth. Over-calling is safe
here and under-calling is not, because a Poor Metabolizer reported as
Intermediate receives a fluoropyrimidine dose CPIC says to avoid.

Activity values are in half units so they stay on `Nat`: 0 no function,
1 decreased function (CPIC's 0.5), 2 normal (1.0).

**What is general and what is not.** `dpydTierMonotone` and `twoSmallest_le`
below hold for every input, by induction, with no bound at all. The minimality
claim that carries the clinical argument, `twoSmallestIsMinimal`, is proved by
enumeration over every allele multiset up to six alleles: twice the four a
patient could carry under today's table, and more than a diplotype has copies.
A general proof of it needs the fold's monotonicity in its starting pair, which
is a real piece of work and is not done here. Saying so is the point: an
enumerated claim dressed up as a general one would be worse than no claim.
-/

namespace ClawBio.Pharmgx

set_option maxRecDepth 1000000

/-- CPIC's DPYD score to phenotype map, as a tier: 0 poor, 1 intermediate,
2 normal. The tier form of `dpydExpected` in `Rules.lean`. -/
def dpydTier (score : Nat) : Nat :=
  if score ≤ 1 then 0 else if score ≤ 3 then 1 else 2

/-- **The phenotype never improves as the activity score falls.** For every
score, with no bound. Together with minimality below, this is what makes
keeping the two lowest-function alleles the safe direction to err in. -/
theorem dpydTierMonotone {x y : Nat} (h : x ≤ y) : dpydTier x ≤ dpydTier y := by
  unfold dpydTier
  by_cases hx1 : x ≤ 1 <;> by_cases hx3 : x ≤ 3 <;>
    by_cases hy1 : y ≤ 1 <;> by_cases hy3 : y ≤ 3 <;>
    simp [hx1, hx3, hy1, hy3] <;> omega

/-- **Keeping alleles never raises the pair.** `twoSmallest` returns a pair no
larger than the one it started from, in both components, for every list and
every starting pair. Proved by induction, so it holds for any number of
alleles. The baseline pair is the patient's two normal copies, so this says a
variant allele can only lower the score, never raise it. -/
theorem twoSmallest_le (xs : List Nat) (a b : Nat) (hab : a ≤ b) :
    (twoSmallest xs (a, b)).1 ≤ a ∧ (twoSmallest xs (a, b)).2 ≤ b := by
  unfold twoSmallest
  induction xs generalizing a b with
  | nil => exact ⟨Nat.le_refl a, Nat.le_refl b⟩
  | cons x rest ih =>
    simp only [List.foldl_cons]
    by_cases h1 : x < a
    · simp only [h1, if_pos]
      have h : x ≤ a := Nat.le_of_lt h1
      have := ih x a h
      exact ⟨Nat.le_trans this.1 h, Nat.le_trans this.2 hab⟩
    · simp only [h1, if_neg, not_false_iff]
      by_cases h2 : x < b
      · simp only [h2, if_pos]
        have h : a ≤ x := Nat.le_of_not_lt h1
        have := ih a x h
        exact ⟨this.1, Nat.le_trans this.2 (Nat.le_of_lt h2)⟩
      · simp only [h2, if_neg, not_false_iff]
        exact ih a b hab

/-- The sum of the pair: the activity score a diplotype is given. -/
def pairScore (p : Nat × Nat) : Nat := p.1 + p.2

/-- Every allele multiset of up to six alleles, each no function (0),
decreased function (1) or normal (2). A DPYD diplotype has two copies and
today's table has four SNPs, so this covers twice what a patient could
present under it. -/
def alleleLists : List (List Nat) :=
  (List.range 7).flatMap fun n =>
    (List.replicate n ([0, 1, 2] : List Nat)).foldl
      (fun acc choices => acc.flatMap fun pre => choices.map fun c => pre ++ [c])
      [[]]

/-- Every way the true phase could pick two of a patient's alleles: any two
distinct positions in the list. -/
def pairsOf (xs : List Nat) : List (Nat × Nat) :=
  (List.range xs.length).flatMap fun i =>
    (List.range xs.length).filterMap fun j =>
      if i < j then some (xs[i]!, xs[j]!) else none

/-- **The reported score is the lowest any phase could give.** For every
allele multiset in `alleleLists`, the two lowest-function alleles sum to no
more than any other two of the patient's alleles. With `dpydTierMonotone`,
that means the reported phenotype is at least as severe as the truth whatever
the real phase is: the call can over-call, never under-call.

Enumerated, not general: see the note at the top of this file. -/
theorem twoSmallestIsMinimal :
    alleleLists.all (fun xs =>
      (pairsOf xs).all fun (x, y) =>
        pairScore (twoSmallest xs (2, 2)) ≤ x + y) = true := by
  decide

/-- The space the claim above was checked over, pinned down so it cannot
shrink unnoticed: every list of length 0 to 6 over three allele values. -/
theorem alleleListsComplete :
    alleleLists.length = ((List.range 7).map (fun n => 3 ^ n)).sum := by
  decide

end ClawBio.Pharmgx
