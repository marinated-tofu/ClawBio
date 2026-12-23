import ClawBio.Crispr.Triage

/-!
# The inputs crispr-screen-triage used to get wrong

This file recorded three defects as counterexamples. All three are fixed in
`skills/crispr-screen-triage/crispr_screen_triage.py`, and the rules they
broke are now proved for every gene in `Rules.lean`:
`topHitNeedsTwoGuides`, `topHitNeedsTwoWellCoveredGuides` and
`topHitIsAlwaysDepleted`.

What is left here is the regression pin: the exact genes that used to be
miscalled, and what the fixed code says about them now. A general theorem says
no gene can be miscalled; these say that *these* genes are not, which is the
claim a reader of the old findings wants to check. `ClawBio.lean` imports this
module, so the pins are built with the rest.

The two defects that were not about the triage arithmetic — a `NaN` count made
a gene's label depend on the order of the rows in the CSV, and a negative
control count raised an uncaught `ZeroDivisionError` — cannot be stated here,
because the fix was to refuse those values before they reach anything this
model covers. They are pinned in
`skills/crispr-screen-triage/tests/test_crispr_screen_triage_properties.py`.
-/

namespace ClawBio.Crispr

set_option maxRecDepth 1000000

/-- **Was: a single guide could be called `high`.** A lone guide at log2FC
-2.000 with druggability 1.000 scores exactly the 1.35 high cutoff and used to
be reported as `high`. It is now `watch`, with `insufficient_guides` as the
reason, and the score is unchanged — the row still says 1.35. -/
theorem singleGuideIsWatchedNotCalled :
    let g : Gene := { guides := [⟨-2000, true⟩], ess := 0, drug := 1000 }
    (scoreOfGene g == highScore)
      && (priorityOf g == Priority.watch)
      && (reasonOf g == Reason.insufficientGuides) = true := by
  decide

/-- **Was: a low-coverage gene could be called `high`.** Two guides seen 20
and 21 times in the control and not at all after treatment are a 4.4-fold log2
dropout on 41 reads between them. Both are under `lowCountReads`, so the gene
is now `watch` with `lowCoverage`, however depleted the score says it is. -/
theorem lowCoverageIsWatchedNotCalled :
    let g : Gene := { guides := [⟨-4392, false⟩, ⟨-4392, false⟩], ess := 0, drug := 0 }
    (scoreOfGene g > highScore)
      && (priorityOf g == Priority.watch)
      && (reasonOf g == Reason.lowCoverage) = true := by
  decide

/-- The same gene with both guides sequenced deeply is called, so the fix
withholds the call for want of coverage and not for the fold change. -/
theorem theSameGeneDeeplySequencedIsCalled :
    let g : Gene := { guides := [⟨-4392, true⟩, ⟨-4392, true⟩], ess := 0, drug := 0 }
    (priorityOf g == Priority.high) && (reasonOf g == Reason.none) = true := by
  decide

/-- **Was: an out-of-range annotation alone made a top hit.** A gene enriched
two-fold with a druggability of 3.250 scored 0.8125 and was reported as a
`medium` top hit, above a gene depleted to the documented -1.0 median.
`load_counts` and `triage_genes` now refuse any annotation outside
`annotationMin` to `annotationMax`, so that gene cannot be built from a file,
and `Rules.topHitIsAlwaysDepleted` proves no in-range gene can do it either.
What is pinned here is that 3.250 really is outside the accepted range, and
that the score it used to reach really did beat a real hit. -/
theorem outOfRangeAnnotationIsOutsideTheAcceptedRange :
    let outOfRange : Int := 3250
    let realHit : Gene := { guides := [⟨-1000, true⟩, ⟨-1000, true⟩], ess := 0, drug := 0 }
    (outOfRange > annotationMax)
      && (druggabilityCoeff * outOfRange > scoreOfGene realHit) = true := by
  decide

end ClawBio.Crispr
