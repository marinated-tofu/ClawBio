import ClawBio.Crispr.Triage

/-!
# Rules crispr-screen-triage does not keep

Each theorem here was a rule stated in `Rules.lean` first and moved once it
turned out to be false. The rule is written out in the comment, and the
theorem exhibits the counterexample, so the file fails to build if the
behaviour is ever fixed, rather than going quiet. Nothing here is patched: a
change to a triage threshold is a functional-genomics decision, not a
verification one.

Every counterexample below is also reproduced against the real Python:
`skills/crispr-screen-triage/tests/test_crispr_screen_triage_properties.py`
runs each one through `triage_genes` in an `xfail(strict=True)` test.

Two further defects found on the Python are not expressible here, because
they are outside the arithmetic this model covers, and live in that pytest
alone: a `NaN` count makes the gene's label depend on the order of the rows in
the CSV, and a negative control count raises an uncaught `ZeroDivisionError`.
-/

namespace ClawBio.Crispr

set_option maxRecDepth 1000000

/-- **Rule, not kept: a gene with too few guides never gets a confident hit
call.** Every CRISPR screen analysis method requires replicate guides before
calling a gene; a single guide's dropout is as likely to be a cutting-site
artefact, an off-target effect or a cloning skew as it is a real fitness
effect. `_priority` never reads `guide_count`, so one guide is enough.

The counterexample is a gene with a single guide at log2FC -2.000 and
druggability 1.000, which scores exactly the 1.35 high cutoff. -/
theorem singleGuideCanBeHigh :
    let g : Gene := { lfcs := [-2000], ess := 0, drug := 1000 }
    (g.lfcs.length == 1) && (priorityOf g == Priority.high) = true := by
  decide

/-- **Rule, not kept: a gene whose guides are all below the low-coverage read
cutoff never gets a confident hit call.** `triage_genes` computes
`low_count = control + treatment < 100` for every guide and reports
`low_count_guides` per gene, but `_priority` never consults it. A guide seen
20 times in the control and 0 times after treatment is a 4.4-fold log2
depletion on 20 reads, which is the classic low-coverage dropout artefact, and
it is called `high` on its own with both annotations at zero.

`low_count` is the only coverage check the skill performs, so this is a flag
that is computed, reported and then ignored by the decision that matters. -/
theorem lowCoverageCanBeHigh :
    let g : Gene := geneOf lowCoverageGene
    (g.lfcs.length == 1) && (g.ess == 0) && (g.drug == 0)
      && (priorityOf g == Priority.high) = true := by
  decide

/-- **Rule, not kept: the annotations alone never make a gene a top hit.**
`Rules.annotationsAloneAreNotATopHit` proves this for annotations inside the
0-to-1 range `SKILL.md` documents. `load_counts` coerces the `essentiality`
and `druggability` columns with `float()` and checks nothing else, so a column
on any other scale — a percentage, a raw ChEMBL or DepMap figure, a sign
error — passes straight into the weighted sum.

A gene with druggability 3.250 and no depletion at all scores 0.8125 and is
reported as a `medium` top hit. The same gene with its guides *enriched*
two-fold is still a top hit: `depletion2` floors the effect-size term at
zero, so there is nothing in the score to contradict the annotation. -/
theorem outOfRangeAnnotationAloneIsATopHit :
    let flat : Gene := { lfcs := [0], ess := 0, drug := 3250 }
    let enriched : Gene := { lfcs := [2000], ess := 0, drug := 3250 }
    (priorityOf flat == Priority.medium) && (priorityOf enriched == Priority.medium)
      && (isTopHit (priorityOf enriched)) = true := by
  decide

/-- The same input also outranks a real hit. `triage_genes` sorts the gene
table by `priority_score`, so the enriched gene above is listed above a gene
depleted exactly to the median the skill documents as the bar for a high call,
which is the row a reader takes as the screen's answer. -/
theorem outOfRangeAnnotationOutranksARealHit :
    scoreOfGene { lfcs := [2000], ess := 0, drug := 3250 }
      > scoreOfGene { lfcs := [-1000], ess := 0, drug := 0 } := by
  decide

end ClawBio.Crispr
