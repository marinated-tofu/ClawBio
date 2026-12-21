// A TypeScript mirror of the combining rules in
// skills/cnv-acmg-classifier/cnv_acmg_classifier.py: how Sections 1 to 5 of
// the ClinGen/ACMG CNV scoring metric (Riggs 2020) add up, and how the total
// becomes a classification.
//
// This models the combining layer only, not the coordinate work. The inputs
// are what score_cnv has decided by the time it starts adding points: whether
// the CNV has genomic content, which Section 2 option fired, how many genes
// it spans, the curator's case evidence, and the inheritance. Everything
// upstream of that (gene overlap, breakpoint geometry, the dosage map) is
// covered by the skill's own tests.
//
// tests/formal/test_cnv_acmg_conformance.py replays every input in this
// model's space through the real score_cnv, with CNVs and a gene model built
// to produce each one, so the two cannot drift apart unnoticed.

// Points, from the constants at the top of cnv_acmg_classifier.py.
export const PATHOGENIC = 99; // 0.99, in hundredths so the model stays on integers
export const LIKELY_PATHOGENIC = 90;
export const LIKELY_BENIGN = -90;
export const BENIGN = -99;
export const DE_NOVO_POINTS = 45;
export const INHERITED_POINTS = -30;
export const CASE_EVIDENCE_CAP = 90;

export type CnvType = "loss" | "gain";
export type Section2 = "none" | "benign_container" | "complete" | "partial_lof" | "partial_uncertain";
export type Inheritance = "unknown" | "de_novo" | "inherited_unaffected";

export interface Input {
  cnvType: CnvType;
  section2: Section2;
  genes: number;
  casePoints: number; // hundredths, as given by the analyst, before clamping
  inheritance: Inheritance;
}

// _gene_count_points
export const geneCountPoints = (cnvType: CnvType, n: number): number => {
  if (cnvType === "loss") {
    if (n >= 35) return 90;
    if (n >= 25) return 45;
    return 0;
  }
  if (n >= 50) return 90;
  if (n >= 35) return 45;
  return 0;
};

export const section2Points = (s: Section2): number => {
  switch (s) {
    case "benign_container":
      return -100;
    case "complete":
      return 100;
    case "partial_lof":
      return 90;
    default:
      return 0;
  }
};

// A complete established or benign call is the only thing that suppresses
// Section 3; a zero-scoring partial does not.
export const suppressesGeneCount = (s: Section2): boolean =>
  s === "benign_container" || s === "complete";

// Section 1: a CNV has genomic content when it spans a gene or overlaps a
// known functional element. score_cnv derives this the same way, so it is not
// a free input: with no genes and no dosage hit there is nothing to score.
export const hasContent = (input: Input): boolean => input.genes > 0 || input.section2 !== "none";

export const score = (input: Input): number => {
  if (!hasContent(input)) return -60; // 1B, and score_cnv returns straight away
  let total = 0; // 1A contributes 0
  total += section2Points(input.section2);
  if (!suppressesGeneCount(input.section2)) total += geneCountPoints(input.cnvType, input.genes);
  if (input.casePoints !== 0) {
    total += Math.max(-CASE_EVIDENCE_CAP, Math.min(CASE_EVIDENCE_CAP, input.casePoints));
  }
  if (input.inheritance === "de_novo") total += DE_NOVO_POINTS;
  else if (input.inheritance === "inherited_unaffected") total += INHERITED_POINTS;
  return total;
};

// classify_score
export const classify = (total: number): string => {
  if (total >= PATHOGENIC) return "Pathogenic";
  if (total >= LIKELY_PATHOGENIC) return "Likely pathogenic";
  if (total > LIKELY_BENIGN) return "Variant of uncertain significance";
  if (total > BENIGN) return "Likely benign";
  return "Benign";
};

// Pathogenic is the strongest; rank lets a model say "no weaker than".
export const RANK: Record<string, number> = {
  Benign: 0,
  "Likely benign": 1,
  "Variant of uncertain significance": 2,
  "Likely pathogenic": 3,
  Pathogenic: 4,
};

export const rank = (input: Input): number => RANK[classify(score(input))];
