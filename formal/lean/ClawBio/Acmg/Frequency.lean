import ClawBio.Acmg.Rules

/-!
# Frequency moves clinical-variant-reporter's call one way only

Three of the twelve criteria read the gnomAD allele frequency: BA1 and BS1
switch **on** as it rises, PM2 switches **off**. The rule is that all three
therefore move the call the same way -- a commoner variant is never called
more pathogenic, which is the other half of finding 1 of
`formal/audits/clinical-variant-skills.md`, where a neighbouring allele's
frequency of 0.12 turned a `stop_gained` at 4e-06 into `Benign`.

It is stated for every pair of `Int` frequencies rather than over the
enumerated space. The pairwise enumerated form -- 16,800 variants against each
of seven frequencies, 117,600 classifications -- was killed for memory twice
on this machine; the general proof is both stronger and cheap, because it
composes the two monotonicity theorems of `Rules.lean` with three one-line
facts about the criteria. The enumerated companion at the end classifies each
input at its own frequency and at the next one up, which is two passes rather
than seven, and keeps the general claim from being about a `tallyOf` the
kernel never evaluates.
-/

namespace ClawBio.Acmg

set_option maxRecDepth 100000
set_option maxHeartbeats 4000000


theorem ba1_mono (e : Evidence) {x y : Int} (h : x ≤ y)
    (hx : ba1 { e with af := some x } = true) : ba1 { e with af := some y } = true := by
  simp only [ba1, decide_eq_true_eq] at hx ⊢
  omega

theorem bs1_mono (e : Evidence) {x y : Int} (h : x ≤ y)
    (hx : bs1 { e with af := some x } = true) : bs1 { e with af := some y } = true := by
  simp only [bs1, decide_eq_true_eq] at hx ⊢
  omega

theorem pm2_antitone (e : Evidence) {x y : Int} (h : x ≤ y)
    (hy : pm2 { e with af := some y } = true) : pm2 { e with af := some x } = true := by
  simp only [pm2, decide_eq_true_eq] at hy ⊢
  omega

private theorem bool_le {a b : Bool} (h : a = true → b = true) :
    (if a then 1 else 0) ≤ (if b then (1:Nat) else 0) := by
  cases a <;> cases b <;> simp_all

theorem commonerVariantIsNeverMorePathogenic (e : Evidence) {x y : Int} (h : x ≤ y) :
    rankOf { e with af := some y } ≤ rankOf { e with af := some x } := by
  have hba : (tallyOf { e with af := some x }).ba ≤ (tallyOf { e with af := some y }).ba :=
    bool_le (ba1_mono e h)
  have hbs : (tallyOf { e with af := some x }).bs ≤ (tallyOf { e with af := some y }).bs :=
    bool_le (bs1_mono e h)
  have hpm : (tallyOf { e with af := some y }).pm ≤ (tallyOf { e with af := some x }).pm := by
    have h2 := bool_le (pm2_antitone e h)
    have e1 : pm1 { e with af := some y } = pm1 { e with af := some x } := by
      simp [pm1, isMissense]
    have e4 : pm4 { e with af := some y } = pm4 { e with af := some x } := by
      simp [pm4, isInframe]
    simp only [tallyOf, e1, e4]
    omega
  have step1 : tierOf { tallyOf { e with af := some x } with
      pm := (tallyOf { e with af := some y }).pm }
      ≤ tierOf (tallyOf { e with af := some x }) :=
    morePathogenicEvidenceNeverWeakens rfl rfl rfl (Nat.le_refl _) (Nat.le_refl _) hpm
      (Nat.le_refl _)
  have step2 : tierOf (tallyOf { e with af := some y })
      ≤ tierOf { tallyOf { e with af := some x } with
          pm := (tallyOf { e with af := some y }).pm } := by
    refine moreBenignEvidenceNeverStrengthens ?_ ?_ ?_ ?_ ?_ ?_ ?_
    · simp [tallyOf, pvs1, isLof]
    · simp [tallyOf, ps1, isMissense]
    · simp
    · simp [tallyOf, pp3, pp5, isMissense, pp3Support]
    · simpa using hba
    · simpa using hbs
    · simp [tallyOf, bp4, bp6, bp7, isSynonymous, bp4Support]
  exact Nat.le_trans step2 step1


/-- The next frequency up in `afValues`, for the enumerated companion below.
`none` -- absent from gnomAD -- has no place in the order and maps to itself,
which makes its row of the check trivially true rather than quietly skipped. -/
def nextAf : Option Int → Option Int
  | some 0 => some 99
  | some 99 => some 100
  | some 100 => some 10000
  | some 10000 => some 10001
  | some 10001 => some 50001
  | x => x

/-- Every enumerated input, classified at its own frequency and at the next
one up: the step never raises the class. Together with `afValues` being
sorted, the steps chain into the pairwise claim the theorem above proves in
general. -/
theorem commonerStepsEnumerated :
    Evidence.all (fun e => rankOf { e with af := nextAf e.af } ≤ rankOf e) = true := by
  decide +kernel

/-- The steps really do walk the whole of `afValues`, so "the next one up"
covers every ordered pair by transitivity rather than only some of them. -/
theorem nextAfWalksTheSpace :
    afValues = [none, some 0, some 99, some 100, some 10000, some 10001, some 50001]
      ∧ (afValues.drop 1).all (fun a =>
          match a with
          | none => false
          | some x => afValues.contains (nextAf (some x))) = true := by
  refine ⟨rfl, rfl⟩

end ClawBio.Acmg
