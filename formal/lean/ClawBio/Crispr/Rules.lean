import ClawBio.Crispr.Triage

/-!
# The rules crispr-screen-triage keeps

Every theorem is closed by `decide`, Lean's kernel evaluating the proposition,
or by `omega` on the arithmetic. No `native_decide`: the compiler stays out of
the trusted base.

Two kinds of statement live here, and the difference matters when reading a
claim.

* **For every gene, or every `Int`.** The gate, the direction and the
  monotonicity rules are proved about the mirrored functions themselves, with
  no bound on the inputs. These are the strong ones.
* **Over the enumerated space.** 1,340 genes, each of which
  `tests/formal/test_crispr_conformance.py` replays through the real
  `triage_genes`, so what the general theorems are about is the shipped
  behaviour and not an idealisation of it. `inputCount` and `inputsComplete`
  pin that space down, so narrowing what "every input" means would have to
  break a theorem first.

Three rules in an earlier round of this file did not hold and were recorded as
counterexamples in a `Findings.lean`: a gene with one guide could be called
`high`, a gene whose guides were all below the read cutoff could be called
`high`, and an annotation outside the documented range could make an *enriched*
gene a top hit. All three are fixed in the skill, so that file is gone and the
rules are stated here as rules: `topHitNeedsTwoGuides`,
`topHitNeedsTwoWellCoveredGuides` and `topHitIsAlwaysDepleted`.
-/

namespace ClawBio.Crispr

set_option maxRecDepth 1000000

/-! ## The input space -/

theorem inputCount : tableInputs.length = 1340 := by decide

/-- Family A is every shape against every median that shape can carry,
against every annotation pair, fully covered. Family B is every flat shape
against every coverage-family median, against every number of well-covered
guides from none to all, against the same annotation pairs. -/
theorem inputsComplete :
    scoreInputs.length =
        (([Shape.one, Shape.two, Shape.threeFlanked, Shape.fourFlanked].map fun s =>
            (medianValues2.filter fun m => (lfcsOf s m).isSome).length).sum)
          * essValues.length * drugValues.length
      ∧ coverageInputs.length =
        (([Shape.one, Shape.flatTwo, Shape.flatThree].map fun s =>
            (coverageMedians2.filter fun m => (lfcsOf s m).isSome).length
              * (((lfcsOf s 0).getD []).length + 1)).sum)
          * essValues.length * drugValues.length
      ∧ tableInputs.length = scoreInputs.length + coverageInputs.length := by
  decide

/-- Every gene's constructed guides really do have the median its input
claims, so no rule below is quietly checked on a different gene. This also
exercises `median2` itself, the mirror of Python's `_median`. -/
theorem medianMatchesShape :
    tableInputs.all (fun i => median2 (lfcsOfGene (geneOf i)) == i.median2) = true := by
  decide

/-- And the coverage its input claims. -/
theorem coveredMatchesInput :
    tableInputs.all (fun i => wellCoveredCount (geneOf i) == i.covered) = true := by
  decide

/-- The space covers one to four guides per gene, and the flanked shapes put
guides far outside every threshold. A mean would be dragged to the flank; the
median is not. -/
theorem guideCountsCovered :
    ([1, 2, 3, 4] : List Nat).all (fun n =>
      tableInputs.any fun i => guideCount (geneOf i) == n) = true := by
  decide

/-- Every reason the gate can give is reached by some gene in the space, and
so is a gene the gate lets through. A rule about a branch nothing reaches
passes for free; this is what keeps the gate rules below from being vacuous. -/
theorem everyReasonIsReached :
    [Reason.none, Reason.insufficientGuides, Reason.lowCoverage].all (fun r =>
      tableInputs.any fun i => reasonOf (geneOf i) == r) = true := by
  decide

/-! ## The evidence gate

A gene needs `minWellCoveredGuides` guides above the skill's own
`lowCountReads` cutoff before its score is allowed to call it a hit. Below
that it keeps its score, stays in the table and is reported as `watch` with
the reason. These rules hold for every gene, not only the enumerated ones. -/

/-- A gene cannot have more well-covered guides than guides. -/
theorem wellCoveredLeGuideCount (g : Gene) : wellCoveredCount g ≤ guideCount g := by
  simp only [wellCoveredCount, guideCount]
  exact List.length_filter_le _ _

theorem reasonNoneOfCovered (g : Gene) (h : minWellCoveredGuides ≤ wellCoveredCount g) :
    reasonOf g = Reason.none := by
  have hle : wellCoveredCount g ≤ guideCount g := wellCoveredLeGuideCount g
  simp only [reasonOf]
  split
  · omega
  · split
    · omega
    · rfl

/-- **1. A gene the gate holds back is `watch`,** whatever its score says. -/
theorem gatedGeneIsWatch (g : Gene) (h : reasonOf g ≠ Reason.none) :
    priorityOf g = Priority.watch := by
  simp only [priorityOf]
  rw [if_neg]
  simpa using h

/-- **2. A top hit always has at least `minWellCoveredGuides` well-covered
guides.** This is the rule the earlier code broke: a single guide seen 20
times in the control and not at all after treatment was called `high` on its
own. -/
theorem topHitNeedsTwoWellCoveredGuides (g : Gene) (h : isTopHit (priorityOf g) = true) :
    minWellCoveredGuides ≤ wellCoveredCount g := by
  by_cases hc : minWellCoveredGuides ≤ wellCoveredCount g
  · exact hc
  · exfalso
    have : reasonOf g ≠ Reason.none := by
      simp only [reasonOf]
      split <;> simp_all <;> omega
    simp [gatedGeneIsWatch g this, isTopHit] at h

/-- **3. A top hit always has at least `minWellCoveredGuides` guides.** -/
theorem topHitNeedsTwoGuides (g : Gene) (h : isTopHit (priorityOf g) = true) :
    minWellCoveredGuides ≤ guideCount g :=
  Nat.le_trans (topHitNeedsTwoWellCoveredGuides g h) (wellCoveredLeGuideCount g)

/-- **4. The gate does not touch the score.** `priority_score` is the same
whether or not the gate lets the gene through, which is what keeps a withheld
gene's row informative rather than blank. -/
theorem scoreIgnoresCoverage (g g' : Gene)
    (hl : lfcsOfGene g = lfcsOfGene g') (he : g.ess = g'.ess) (hd : g.drug = g'.drug) :
    scoreOfGene g = scoreOfGene g' := by
  simp only [scoreOfGene, medianOf, hl, he, hd]

/-- **5. The call depends on the guides only through their fold changes and
how many are well covered.** *Which* guides are the covered ones cannot
change the answer, and neither can the order they arrive in beyond what the
median already uses. -/
theorem callDependsOnlyOnMedianAndCounts (g g' : Gene)
    (hl : lfcsOfGene g = lfcsOfGene g') (he : g.ess = g'.ess) (hd : g.drug = g'.drug)
    (hc : wellCoveredCount g = wellCoveredCount g') :
    priorityOf g = priorityOf g' := by
  have hn : guideCount g = guideCount g' := by
    have := congrArg List.length hl
    simpa [lfcsOfGene, guideCount] using this
  simp only [priorityOf, scoreOfGene, medianOf, reasonOf, hl, he, hd, hc, hn]

/-- **6. The gate is a step function at the cutoff.** Two genes that both
clear it get the same call, however many well-covered guides they have. This
is what makes it enough for `coverageInputs` to stop counting at
`minWellCoveredGuides`: no larger count can behave differently. -/
theorem gateIsAStepAtTheCutoff (g g' : Gene)
    (hl : lfcsOfGene g = lfcsOfGene g') (he : g.ess = g'.ess) (hd : g.drug = g'.drug)
    (h1 : minWellCoveredGuides ≤ wellCoveredCount g)
    (h2 : minWellCoveredGuides ≤ wellCoveredCount g') :
    priorityOf g = priorityOf g' := by
  simp only [priorityOf, reasonNoneOfCovered g h1, reasonNoneOfCovered g' h2,
    scoreOfGene, medianOf, hl, he, hd]

/-- The same, over the enumerated space, so the general theorems above are
tied to genes the conformance test really replays. -/
theorem noTopHitWithoutEvidenceEnumerated :
    tableInputs.all (fun i =>
      let g := geneOf i
      !isTopHit (priorityOf g)
        || (minWellCoveredGuides ≤ wellCoveredCount g && minWellCoveredGuides ≤ guideCount g))
      = true := by
  decide

theorem gatedGeneIsWatchEnumerated :
    tableInputs.all (fun i =>
      reasonOf (geneOf i) == Reason.none || priorityOf (geneOf i) == Priority.watch) = true := by
  decide

/-! ## Monotonicity

The rule AGENTS.md asks of a combining rule, "more evidence in one direction
never moves the result the other way", in the three directions this score has.
Each is proved first about `_priority` and the score for every `Int`, and then
about whole genes, where the gate has to be shown not to interfere. The
gene-level theorems quantify over every gene, which is strictly more than an
enumeration over the space would say, so no enumerated counterpart is
stated. -/

/-- A higher score never gives a weaker label, at a fixed median. -/
theorem higherScoreNeverWeakens (s s' m : Int) (h : s ≤ s') :
    rank (priority s m) ≤ rank (priority s' m) := by
  simp only [priority, Bool.and_eq_true, decide_eq_true_eq]
  repeat' split
  all_goals simp only [rank]
  all_goals omega

/-- **7. More depletion is never a weaker call.** A more negative median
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

theorem reasonAgrees (g g' : Gene)
    (hn : guideCount g = guideCount g') (hc : wellCoveredCount g = wellCoveredCount g') :
    reasonOf g = reasonOf g' := by
  simp only [reasonOf, hn, hc]

/-- **8. The same, for whole genes.** Two genes with the same guide count and
the same coverage, the second depleted at least as far: the second is never
the weaker call. The gate cannot interfere, because it reads neither the
median nor the score. -/
theorem geneMoreDepletionNeverWeakens (g g' : Gene)
    (hn : guideCount g = guideCount g') (hc : wellCoveredCount g = wellCoveredCount g')
    (he : g.ess = g'.ess) (hd : g.drug = g'.drug) (hm : medianOf g' ≤ medianOf g) :
    rankOf g ≤ rankOf g' := by
  simp only [rankOf, priorityOf, scoreOfGene, reasonAgrees g g' hn hc, he, hd]
  split
  · exact moreDepletionNeverWeakens _ _ _ _ hm
  · simp [rank]

/-- **9. A higher annotation is never a weaker call**, in either column. -/
theorem geneMoreAnnotationNeverWeakens (g g' : Gene)
    (hn : guideCount g = guideCount g') (hc : wellCoveredCount g = wellCoveredCount g')
    (hl : lfcsOfGene g = lfcsOfGene g')
    (he : g.ess ≤ g'.ess) (hd : g.drug ≤ g'.drug) :
    rankOf g ≤ rankOf g' := by
  have hm : medianOf g = medianOf g' := by simp only [medianOf, hl]
  have hs : scoreOfGene g ≤ scoreOfGene g' := by
    simp only [scoreOfGene, hm, scoreOf, druggabilityCoeff, essentialityCoeff]
    omega
  simp only [rankOf, priorityOf, reasonAgrees g g' hn hc, hm]
  split
  · exact higherScoreNeverWeakens _ _ _ hs
  · simp [rank]

/-! ## Boundaries

`_priority` is a step function, so what matters is which side of each cutoff a
value exactly on it lands. `SKILL.md` documents "High requires score >= 1.35
and median log2FC <= -1.0", both inclusive. -/

/-- **10. A gene exactly on both high cutoffs is high.** -/
theorem onBothHighCutoffsIsHigh : priority highScore highMedian2 = Priority.high := by
  decide

/-- **11. A gene exactly on the medium cutoff is at least medium.** -/
theorem onMediumCutoffIsTopHit (m : Int) : isTopHit (priority mediumScore m) = true := by
  simp only [priority, isTopHit, highScore, mediumScore]
  split <;> simp_all

/-- **12. One step under either high cutoff is not high.** A median of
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

/-- The same, over the enumerated genes: a gene sitting exactly on `highScore`
with the gate satisfied is in the space and is called `high`, and no gene over
the median cutoff is. The `-4000` median with druggability 1.000 and
essentiality 0 is the one on the score cutoff exactly. -/
theorem highBoundaryEnumerated :
    (tableInputs.any fun i =>
        scoreOfGene (geneOf i) == highScore && priorityOf (geneOf i) == Priority.high)
      && (tableInputs.all fun i =>
        i.median2 ≤ highMedian2 || priorityOf (geneOf i) != Priority.high) = true := by
  decide

/-! ## Direction

`SKILL.md` calls this a depletion screen: the score is
`0.55 * max(0, -median_log2FC) + ...`. So depletion and enrichment are
deliberately *not* symmetric, and the rules state the asymmetry the skill
claims rather than a symmetry it does not. -/

/-- **13. Enrichment is worth exactly nothing, however large.** Two genes with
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

/-- **14. An enrichment is never a stronger call than the depletion of the
same magnitude.** The converse of rule 7, in the sign the skill cares about:
reading the direction backwards would make these equal for every gene. -/
theorem enrichmentNeverBeatsDepletion (m ess drug : Int) (h : 0 ≤ m) :
    rank (priority (scoreOf m ess drug) m)
      ≤ rank (priority (scoreOf (-m) ess drug) (-m)) :=
  moreDepletionNeverWeakens m (-m) ess drug (by omega)

/-! ## What a top hit means -/

/-- **15. A gene called high is always depleted by at least the documented
amount.** -/
theorem highIsAlwaysDepleted (s m : Int) (h : priority s m = Priority.high) :
    m ≤ highMedian2 := by
  simp only [priority, Bool.and_eq_true, decide_eq_true_eq] at h
  repeat' split at h
  all_goals simp_all

theorem highIsAlwaysDepletedEnumerated :
    tableInputs.all (fun i =>
      priorityOf (geneOf i) != Priority.high || i.median2 ≤ highMedian2) = true := by
  decide

/-- **16. Every top hit is depleted.** Not merely "not enriched": with both
annotations inside the range `load_counts` now enforces, they contribute at
most 0.45 of the 0.75 medium cutoff, so 0.30 has to come from the depletion
term, and the median has to be under -0.545.

This is what replaces the recorded defect where a gene *enriched* two-fold
with a druggability of 3.25 was reported as a top hit: the range check makes
the out-of-range input unreachable, and this theorem says the in-range ones
cannot do it either. -/
theorem topHitIsAlwaysDepleted (g : Gene)
    (he : annotationMin ≤ g.ess) (he' : g.ess ≤ annotationMax)
    (hd : annotationMin ≤ g.drug) (hd' : g.drug ≤ annotationMax)
    (h : isTopHit (priorityOf g) = true) : medianOf g < 0 := by
  simp only [priorityOf] at h
  split at h
  · simp only [isTopHit, priority, Bool.and_eq_true, decide_eq_true_eq] at h
    simp only [annotationMin, annotationMax] at he he' hd hd'
    repeat' split at h
    all_goals simp_all [scoreOfGene, scoreOf, depletion2, depletionCoeff,
      druggabilityCoeff, essentialityCoeff, highScore, mediumScore, highMedian2]
    all_goals omega
  · simp [isTopHit] at h

/-- Every gene in the space has its annotations in range, because `load_counts`
and `triage_genes` refuse anything else, so rule 16 applies to all of it. -/
theorem annotationsAreInRangeEnumerated :
    tableInputs.all (fun i =>
      annotationMin ≤ i.ess && i.ess ≤ annotationMax
        && annotationMin ≤ i.drug && i.drug ≤ annotationMax) = true := by
  decide

theorem topHitIsAlwaysDepletedEnumerated :
    tableInputs.all (fun i =>
      !isTopHit (priorityOf (geneOf i)) || i.median2 < 0) = true := by
  decide

/-- **17. `top_hits` is exactly the genes that are not `watch`.** Pins the
membership test `triage_genes` uses, so the `top_hit_count` in the summary
cannot drift from the labels in the table. -/
theorem topHitIsNotWatch (p : Priority) : isTopHit p = true ↔ rank p ≥ 1 := by
  cases p <;> simp [isTopHit, rank]

end ClawBio.Crispr
