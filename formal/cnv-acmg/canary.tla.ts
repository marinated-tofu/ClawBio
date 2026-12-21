// A deliberately false rule, so a passing run of combine.tla.ts means something.
// See the longer note in pharmgx/canary.tla.ts: when every rule holds, the
// model's only variable never changes and the search ends with one state, so
// "No error has been found" alone cannot tell a real pass from an action that
// was never called. This rule is false for exactly one corner of the input
// space, and TLA-ts has to reach that corner to find it.
// scripts/run-models.mjs expects exit 12.
//
// Run: npx tla cnv-acmg/canary.tla.ts -noTE   (from formal/)

import { classify, score } from "./combine.impl.ts";

let reachedCorner = false;

export const compare = (loss: boolean, s2: 0 | 1 | 2 | 3 | 4, g: 0 | 1 | 2 | 3 | 4 | 5 | 6, inh: 0 | 1 | 2) => {
  if (reachedCorner) return;
  const genes = [0, 24, 25, 34, 35, 49, 50][g];
  const inheritance = (["unknown", "de_novo", "inherited_unaffected"] as const)[inh];
  const section2 = (["none", "benign_container", "complete", "partial_lof", "partial_uncertain"] as const)[s2];
  // The scoring still runs, so a crash in the shared code surfaces here too.
  classify(score({ cnvType: loss ? "loss" : "gain", hasContent: true, section2, genes, casePoints: 200, inheritance }));
  if (!loss && section2 === "partial_uncertain" && genes === 50 && inheritance === "de_novo") reachedCorner = true;
};

export const neverReachesCorner = () => !reachedCorner;
