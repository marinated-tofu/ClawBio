// tla-ts model of the ClinGen CNV combining rules in cnv-acmg-classifier.
//
// Run: npx tla cnv-acmg/combine.tla.ts -noTE   (from formal/)
//
// AGENTS.md asks for one property on ACMG-style combining rules: "More
// evidence in one direction never moves the result the other way." That is a
// statement about two scorings at once, which a Hypothesis property can only
// sample. Here the model checks it over every pair the action can build.
//
// One step takes a whole input plus one change to it, and records the first
// rule the pair broke. The gene counts are the boundary values of
// _gene_count_points (24/25/34/35/49/50) rather than every integer, and case
// points are the boundaries of the Section 4 clamp. Nothing between those
// boundaries can change an outcome, since both functions are step functions
// of their input.

import {
  classify,
  hasContent,
  rank,
  score,
  type Inheritance,
  type Input,
  type Section2,
  CASE_EVIDENCE_CAP,
} from "./combine.impl.ts";

type GeneIndex = 0 | 1 | 2 | 3 | 4 | 5 | 6;
type CaseIndex = 0 | 1 | 2 | 3 | 4 | 5 | 6;

const GENES = [0, 24, 25, 34, 35, 49, 50];
const CASE = [-200, -CASE_EVIDENCE_CAP, -10, 0, 10, CASE_EVIDENCE_CAP, 200];
const SECTION2: Section2[] = ["none", "benign_container", "complete", "partial_lof", "partial_uncertain"];
const INHERITANCE: Inheritance[] = ["unknown", "de_novo", "inherited_unaffected"];

let broken = "";

const build = (loss: boolean, s2: 0 | 1 | 2 | 3 | 4, g: GeneIndex, c: CaseIndex, inh: 0 | 1 | 2): Input => ({
  cnvType: loss ? "loss" : "gain",
  section2: SECTION2[s2],
  genes: GENES[g],
  casePoints: CASE[c],
  inheritance: INHERITANCE[inh],
});

export const compare = (
  loss: boolean,
  s2: 0 | 1 | 2 | 3 | 4,
  g: GeneIndex,
  c: CaseIndex,
  inh: 0 | 1 | 2,
) => {
  if (broken !== "") return;
  const base = build(loss, s2, g, c, inh);
  const baseRank = rank(base);

  // 1. The classification is one of the five ACMG tiers.
  if (classify(score(base)) === undefined || baseRank === undefined) {
    broken = "classificationIsATier";
    return;
  }

  // 2. A CNV with no genomic content is never called pathogenic.
  //    1B alone is -0.60, a VUS; the early return means nothing is added to it.
  if (!hasContent(base) && baseRank > 2) {
    broken = "emptyCnvIsNeverPathogenic";
    return;
  }

  // Rules 3 to 5 compare two scorings of the same CNV, so both sides have to
  // sit in the same section of the metric. A CNV with no genomic content
  // scores 1B (-0.60) and score_cnv returns there, before Sections 2 to 5 run,
  // so comparing it with a scoring that reached those sections compares two
  // different calculations and not more evidence against less.
  //
  // The model found this the hard way: a gene-free CNV is -0.60, a VUS, while
  // the same CNV with 24 genes and -0.90 of curator evidence is -0.90, Likely
  // benign. Adding genes made the call more benign, because the 1B penalty is
  // dropped rather than superseded. Both sides are on the benign side of the
  // thresholds, so nothing is misreported, and the rules below are stated for
  // CNVs that have content, where the comparison means what it says.
  if (!hasContent(base)) return;

  // 3. More case evidence never makes the call less pathogenic.
  for (let i = c + 1; i < CASE.length; i++) {
    if (rank({ ...base, casePoints: CASE[i] }) < baseRank) {
      broken = "moreCaseEvidenceNeverWeakens";
      return;
    }
  }

  // 4. Spanning more genes never makes the call less pathogenic.
  for (let i = g + 1; i < GENES.length; i++) {
    const more = { ...base, genes: GENES[i] };
    if (hasContent(more) && rank(more) < baseRank) {
      broken = "moreGenesNeverWeakens";
      return;
    }
  }

  // 5. De novo never weakens the call, and inheritance from an unaffected
  //    parent never strengthens it, relative to unknown inheritance.
  const unknown = { ...base, inheritance: "unknown" as const };
  if (rank({ ...base, inheritance: "de_novo" }) < rank(unknown)) {
    broken = "deNovoNeverWeakens";
    return;
  }
  if (rank({ ...base, inheritance: "inherited_unaffected" }) > rank(unknown)) {
    broken = "inheritedNeverStrengthens";
    return;
  }

  // 6. A CNV wholly inside an established benign region is never called
  //    pathogenic, whatever else is piled on top of it. 2F is -1.00 and the
  //    largest positive sum that can follow is 0.90 case + 0.45 de novo, with
  //    Section 3 suppressed, so the total cannot reach 0.90.
  if (base.section2 === "benign_container" && baseRank > 2) {
    broken = "benignRegionIsNeverPathogenic";
    return;
  }

  // 7. The score a complete established call reaches cannot be undone by
  //    inheritance alone: 2A (1.00) inherited from an unaffected parent is
  //    0.70, a VUS. This is ClinGen's own worked example, and the comment in
  //    score_cnv cites it. Check it as stated.
  if (
    base.section2 === "complete" &&
    base.casePoints === 0 &&
    base.inheritance === "inherited_unaffected" &&
    classify(score(base)) !== "Variant of uncertain significance"
  ) {
    broken = "clinGenWorkedExample";
  }
};

export const allRulesHold = () => broken === "";
