/-!
# Checking a long list a piece at a time

`decide +kernel` over a whole input space holds everything it evaluated in
memory until the declaration is done. For the pharmgx rules that reached 13 GB
and the kernel was killed. `by_chunks` proves the same statement about the same
list, but hands the kernel one slice per auxiliary lemma, so its memory is
released in between. `all_of_chunks` is the proof that the slices miss nothing.
-/

namespace ClawBio

/-- If `p` holds on each of `m` consecutive slices of length `k`, and those are
long enough to reach the end of `l`, then `p` holds on all of `l`. -/
theorem all_of_chunks {α : Type _} (p : α → Bool) (k : Nat) :
    ∀ (m : Nat) (l : List α), l.length ≤ m * k →
      (∀ i, i < m → ((l.drop (i * k)).take k).all p = true) → l.all p = true := by
  intro m
  induction m with
  | zero =>
    intro l hl _
    have : l = [] := List.eq_nil_of_length_eq_zero (by omega)
    subst this; rfl
  | succ m ih =>
    intro l hl h
    have h0 := h 0 (Nat.succ_pos m)
    rw [Nat.zero_mul, List.drop_zero] at h0
    have hrest : (l.drop k).all p = true := by
      apply ih
      · rw [List.length_drop, Nat.succ_mul] at *; omega
      · intro i hi
        have := h (i + 1) (Nat.succ_lt_succ hi)
        rwa [Nat.succ_mul, Nat.add_comm, ← List.drop_drop] at this
    rw [← List.take_append_drop k l, List.all_append, h0, hrest]; rfl

/-- `by_chunks k m` closes `l.all p = true` with `m` kernel checks of `k`
elements each. It fails, rather than skipping anything, if `m * k` falls short
of the list. -/
macro "by_chunks" k:num m:num : tactic => `(tactic| (
  refine ClawBio.all_of_chunks _ $k $m _ (by decide +kernel) ?_
  intro i hi
  iterate $m (rcases i with _ | i; · decide +kernel)
  omega))

end ClawBio
