import ClawBio.Crispr.Triage

/-!
# The rules crispr-screen-triage keeps

Every theorem is closed by `decide`, Lean's kernel evaluating the proposition,
or by `omega` on the arithmetic. No `native_decide`: the compiler stays out of
the trusted base.

Two kinds of statement live here. The enumerated ones hold over the 800 genes
of `allInputs`, each of which `tests/formal/test_crispr_conformance.py`
replays through the real `triage_genes`, so what is proved is the shipped
behaviour. The general ones hold for every `Int`, which is what makes the
enumeration's boundary-value argument safe: a future weight that makes new
scores reachable cannot turn them false.

Three rules were stated here and do **not** hold. They were not weakened to
make a proof pass; they moved to `Findings.lean`, which states each as a
theorem exhibiting its counterexample:

* a gene with too few guides never gets a confident hit call,
* a gene whose guides are all below the low-coverage read cutoff never gets a
  confident hit call,
* the annotations alone never make a gene a top hit.

The third holds for annotations inside the 0-to-1 range the skill documents,
and is proved below in that form; `load_counts` does not enforce the range,
and outside it the rule fails.
-/

namespace ClawBio.Crispr

set_option maxRecDepth 1000000

/-! ## The input space -/

theorem inputCount : tableInputs.length = 801 := by decide

/-- The space is every shape against every median that shape can carry,
against every annotation pair. Stated so that narrowing what "every input"
means would have to break this theorem first. -/
theorem inputsComplete :
    allInputs.length =
      (([Shape.one, Shape.two, Shape.threeFlanked, Shape.fourFlanked].map fun s =>
          (medianValues2.filter fun m => (lfcsOf s m).isSome).length).sum)
        * essValues.length * drugValues.length := by
  decide

/-- Every gene's constructed guides really do have the median its input
claims, so no rule below is quietly checked on a different gene. This also
exercises `median2` itself, which is the mirror of Python's `_median`. -/
theorem medianMatchesShape :
    tableInputs.all (fun i => median2 (geneOf i).lfcs == i.median2) = true := by
  decide

/-- The space covers one, two, three and four guides per gene, and the
flanked shapes really do put guides far outside the thresholds. A mean would
be dragged to the flank; the median is not. -/
theorem guideCountsCovered :
    ([1, 2, 3, 4] : List Nat).all (fun n =>
      allInputs.any fun i => (geneOf i).lfcs.length == n) = true := by
  decide

/-! ## Monotonicity

The rule AGENTS.md asks of a combining rule, "more evidence in one direction
never moves the result the other way", in the three directions this score has.
Each is proved for every `Int` first and then checked over every pair the
enumeration can build, so a disagreement between the general claim and the
mirror would show up. -/

/-- A higher score never gives a weaker label, at a fixed median. -/
theorem higherScoreNeverWeakens (s s' m : Int) (h : s ≤ s') :
    rank (priority s m) ≤ rank (priority s' m) := by
  simp only [priority, Bool.and_eq_true, decide_eq_true_eq]
  repeat' split
  all_goals simp only [rank]
  all_goals omega

/-- **1. More depletion is never a weaker call.** A more negative median
raises the depletion term and can only bring the median further under its
cutoff, so neither half of `_priority` can turn against the gene. -/
theorem moreDepletionNeverWeakens (m m' ess drug : Int) (h : m' ≤ m) :
    rank (priority (scoreOf m ess drug) m)
      ≤ rank (priority (scoreOf m' ess drug) m') := by
  have hs : scoreOf m ess drug ≤ scoreOf m' ess drug := by
    simp only [scoreOf, depletion2, depletionCoeff, druggabilityCoeff, essentialityCoeff]
    omega
  simp only [priority, Bool.and_eq_true, decide_eq_true_eq]
  repeat' split
  all_goals simp only [rank]
  all_goals omega

theorem moreDepletionNeverWeakensEnumerated :
    allInputs.all (fun i =>
      medianValues2.all fun m =>
        m > i.median2 || rankOf { lfcs := [m], ess := i.ess, drug := i.drug } ≥ rankOf (geneOf i))
      = true := by
  decide

/-- **2. A higher essentiality annotation is never a weaker call.** -/
theorem moreEssentialityNeverWeakens (m ess ess' drug : Int) (h : ess ≤ ess') :
    rank (priority (scoreOf m ess drug) m)
      ≤ rank (priority (scoreOf m ess' drug) m) :=
  higherScoreNeverWeakens _ _ _ (by
    simp only [scoreOf, essentialityCoeff, druggabilityCoeff, depletionCoeff]; omega)

/-- **3. A higher druggability annotation is never a weaker call.** -/
theorem moreDruggabilityNeverWeakens (m ess drug drug' : Int) (h : drug ≤ drug') :
    rank (priority (scoreOf m ess drug) m)
      ≤ rank (priority (scoreOf m ess drug') m) :=
  higherScoreNeverWeakens _ _ _ (by
    simp only [scoreOf, essentialityCoeff, druggabilityCoeff, depletionCoeff]; omega)

theorem moreAnnotationNeverWeakensEnumerated :
    allInputs.all (fun i =>
      essValues.all fun e =>
        drugValues.all fun d =>
          e < i.ess || d < i.drug
            || rankOf { (geneOf i) with ess := e, drug := d } ≥ rankOf (geneOf i)) = true := by
  decide

/-! ## Boundaries

`_priority` is a step function, so what matters is which side of each cutoff a
value exactly on it lands. `SKILL.md` documents "High requires score >= 1.35
and median log2FC <= -1.0", both inclusive. -/

/-- **4. A gene exactly on both high cutoffs is high.** -/
theorem onBothHighCutoffsIsHigh : priority highScore highMedian2 = Priority.high := by
  decide

/-- **5. A gene exactly on the medium cutoff is at least medium.** -/
theorem onMediumCutoffIsTopHit (m : Int) : isTopHit (priority mediumScore m) = true := by
  simp only [priority, isTopHit, highScore, mediumScore]
  split <;> simp_all

/-- **6. One step under either high cutoff is not high.** A median of
-0.9995 fails the median half, and a score of 1.349999 fails the score half,
whatever the other one does. -/
theorem oneStepUnderIsNotHigh (m ess drug : Int) :
    (m = highMedian2 + 1 → priority (scoreOf m ess drug) m ≠ Priority.high)
      ∧ (priority (highScore - 1) m ≠ Priority.high) := by
  constructor
  · intro hm
    subst hm
    simp only [priority, Bool.and_eq_true, decide_eq_true_eq]
    repeat' split
    all_goals simp_all
    all_goals omega
  · simp only [priority, Bool.and_eq_true, decide_eq_true_eq]
    repeat' split
    all_goals simp_all
    all_goals omega

/-- The same, over the enumerated genes: the medians one half-thousandth
either side of each cutoff really are in the space, and they fall apart the
way rules 4 to 6 say. The `-4000` median with druggability 1.000 and
essentiality 0 sits exactly on `highScore`; `-3999` is one step under it. -/
theorem highBoundaryEnumerated :
    (allInputs.any fun i =>
        scoreOfGene (geneOf i) == highScore && priorityOf (geneOf i) == Priority.high)
      && (allInputs.all fun i =>
        i.median2 ≤ highMedian2 || priorityOf (geneOf i) != Priority.high) = true := by
  decide

/-! ## Direction

`SKILL.md` calls this a depletion screen: the score is
`0.55 * max(0, -median_log2FC) + ...`. So depletion and enrichment are
deliberately *not* symmetric, and the rules state the asymmetry the skill
claims rather than a symmetry it does not. -/

/-- **7. Enrichment is worth exactly nothing, however large.** Two genes with
the same annotations and any two non-negative medians score the same and get
the same label. A sign error in the depletion term would break this. -/
theorem enrichmentContributesNothing (m m' ess drug : Int) (h : 0 ≤ m) (h' : 0 ≤ m') :
    scoreOf m ess drug = scoreOf m' ess drug
      ∧ priority (scoreOf m ess drug) m = priority (scoreOf m' ess drug) m' := by
  have e : depletion2 m = depletion2 m' := by
    simp only [depletion2]; omega
  refine ⟨by simp only [scoreOf, e], ?_⟩
  simp only [priority, scoreOf, e, highMedian2, Bool.and_eq_true, decide_eq_true_eq]
  repeat' split
  all_goals simp_all
  all_goals omega

/-- **8. An enrichment is never a stronger call than the depletion of the same
magnitude.** The converse of rule 1, stated in the sign the skill cares about:
reading the direction backwards would make these equal for every gene. -/
theorem enrichmentNeverBeatsDepletion (m ess drug : Int) (h : 0 ≤ m) :
    rank (priority (scoreOf m ess drug) m)
      ≤ rank (priority (scoreOf (-m) ess drug) (-m)) :=
  moreDepletionNeverWeakens m (-m) ess drug (by omega)

/-- **9. A gene called high is always depleted by at least the documented
amount.** Immediate from `_priority`, and worth pinning: it is the one claim
`SKILL.md` makes about what a high call means. -/
theorem highIsAlwaysDepleted (s m : Int) (h : priority s m = Priority.high) :
    m ≤ highMedian2 := by
  simp only [priority, Bool.and_eq_true, decide_eq_true_eq] at h
  repeat' split at h
  all_goals simp_all

theorem highIsAlwaysDepletedEnumerated :
    tableInputs.all (fun i =>
      priorityOf (geneOf i) != Priority.high || i.median2 ≤ highMedian2) = true := by
  decide

/-! ## What a top hit needs -/

/-- **10. The annotations alone never make a gene a top hit**, as long as they
stay inside the 0-to-1 range `SKILL.md` documents: a gene with no depletion at
all tops out at 0.25 + 0.20 = 0.45, under the 0.75 medium cutoff. This is the
rule that keeps a gene with no screen signal out of `top_hits`.

`load_counts` does not enforce that range, and `Findings.lean` records what
happens outside it. -/
theorem annotationsAloneAreNotATopHit (m ess drug : Int)
    (hm : 0 ≤ m) (he : 0 ≤ ess) (he' : ess ≤ 1000) (hd : 0 ≤ drug) (hd' : drug ≤ 1000) :
    isTopHit (priority (scoreOf m ess drug) m) = false := by
  simp only [isTopHit, priority, scoreOf, depletion2, depletionCoeff, druggabilityCoeff,
    essentialityCoeff, highScore, mediumScore]
  split <;> simp_all <;> omega

theorem annotationsAloneAreNotATopHitEnumerated :
    allInputs.all (fun i =>
      i.median2 < 0 || i.ess > 1000 || i.drug > 1000
        || isTopHit (priorityOf (geneOf i)) == false) = true := by
  decide

/-- **11. `top_hits` is exactly the genes that are not `watch`.** Pins the
membership test `triage_genes` uses, so the `top_hit_count` in the summary
cannot drift from the labels in the table. -/
theorem topHitIsNotWatch (p : Priority) : isTopHit p = true ↔ rank p ≥ 1 := by
  cases p <;> simp [isTopHit, rank]

end ClawBio.Crispr
