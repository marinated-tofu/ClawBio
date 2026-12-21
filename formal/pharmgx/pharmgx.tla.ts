// tla-ts model of pharmgx-reporter's genotype -> diplotype -> phenotype calls.
//
// Run: npx tla pharmgx/pharmgx.tla.ts -noTE   (from formal/)
//
// One step evaluates one gene on one chip result and records the first rule
// that broke. TLA-ts calls the action with every gene and every combination
// of alt-allele counts (-1 = the SNP is not on the chip, else 0, 1 or 2
// copies) for up to 5 SNPs, so each rule below is checked against every input
// a caller can produce at the copy-count level: 1,744 of them.
//
// The state is only the broken rule's name, so the search stays small and the
// counterexample is the action's own arguments, which name the gene and the
// genotype that broke the rule.
//
// Rules the code does NOT keep live in findings.tla.ts.
//
// Out of scope here: genotype strings that are not plain ref/alt calls
// (no-calls such as "--", strand flips, tri-allelic sites), and the
// single-SNP genes (VKORC1, SLCO1B1) and MTHFR, which are table lookups
// covered by tests/formal/test_pharmgx_conformance.py.

import { call, type Copies, type GeneName } from "./pharmgx.impl.ts";
import { GENES } from "./genes.generated.ts";

type Calls = [Copies, Copies, Copies, Copies, Copies];

let broken = "";

export const evaluate = (g: GeneName, input: Calls) => {
  if (broken !== "") return;
  const n = GENES[g].variants.length;
  // Inputs past the gene's SNP count are padding; keep one shape per gene.
  for (let i = n; i < 5; i++) if (input[i] !== -1) return;
  const calls = input.slice(0, n);
  if (calls.includes(-1)) return; // partial coverage is findings.tla.ts's subject
  const vs = GENES[g].variants;
  const { diplotype, phenotype } = call(g, calls);

  // 1. Every fully genotyped result maps to a phenotype in the gene's table.
  if (phenotype.startsWith("Unknown")) {
    broken = "fullyTestedIsMapped";
    return;
  }

  // 2. A detected no-function allele never reports normal metabolism.
  let hasNoFunction = false;
  for (let i = 0; i < n; i++) if (calls[i] > 0 && vs[i].effect === "no_function") hasNoFunction = true;
  if (hasNoFunction && phenotype === "Normal Metabolizer") {
    broken = "noFunctionIsNeverNormal";
    return;
  }

  // 3. Two no-function alleles are always a Poor Metabolizer, whichever
  //    variants carry them. This is the rule the DPYD under-call broke.
  let noFunctionCopies = 0;
  for (let i = 0; i < n; i++) if (vs[i].effect === "no_function") noFunctionCopies += calls[i];
  if (noFunctionCopies >= 2 && !phenotype.startsWith("Indeterminate")) {
    const poor = g === "CYP3A5" ? "CYP3A5 Non-expressor" : "Poor Metabolizer";
    if (phenotype !== poor) {
      broken = "twoNoFunctionAllelesArePoor";
      return;
    }
  }

  // 4. DPYD follows CPIC's activity score with the two lowest-function
  //    alleles presumed in trans, which is CPIC's rule for unphased data and
  //    what PR #499 established. DpydConservative.tla proves that keeping the
  //    two lowest-function alleles can only over-call severity, never
  //    under-call it, for any number of variant alleles.
  //    Half units keep the scores integers: no function 0, decreased 1, normal 2.
  if (g === "DPYD") {
    const alleles: number[] = [];
    for (let i = 0; i < n; i++) {
      for (let k = 0; k < calls[i]; k++) alleles.push(vs[i].effect === "no_function" ? 0 : 1);
    }
    alleles.push(2, 2);
    alleles.sort((a, b) => a - b);
    const score = alleles[0] + alleles[1];
    const expected =
      score <= 1 ? "Poor Metabolizer" : score <= 3 ? "Intermediate Metabolizer" : "Normal Metabolizer";
    if (phenotype !== expected) {
      broken = "dpydFollowsCpic";
      return;
    }
  }

  // 5. A reported diplotype always names two alleles, so a reader can see
  //    which copy carries what, unless the report says it cannot tell.
  if (!phenotype.startsWith("Indeterminate") && diplotype.split("/").length !== 2) {
    broken = "diplotypeNamesTwoAlleles";
  }
};

export const allRulesHold = () => broken === "";
