// Properties that pharmgx-reporter does NOT satisfy today.
//
// Each rule below is one a report arguably should keep, and the model finds a
// counterexample for each. They live in their own file so the passing models
// stay a clean gate: scripts/run-models.mjs expects this file to exit 12
// (invariant violated) and fails if it ever exits 0, which would mean a
// finding was fixed without this file being updated.
//
// Run: npx tla pharmgx/findings.tla.ts -noTE   (from formal/)
// To list every input behind a finding, not just the first:
//   node scripts/pharmgx-table.ts --violations

import { call, type Copies, type GeneName } from "./pharmgx.impl.ts";
import { GENES } from "./genes.generated.ts";

type Calls = [Copies, Copies, Copies, Copies, Copies];

let broken = "";

export const evaluate = (g: GeneName, input: Calls) => {
  if (broken !== "") return;
  const n = GENES[g].variants.length;
  for (let i = n; i < 5; i++) if (input[i] !== -1) return;
  const calls = input.slice(0, n);
  const vs = GENES[g].variants;
  const { diplotype, phenotype } = call(g, calls);
  if (phenotype.startsWith("Indeterminate")) return;

  // FINDING 1. A detected variant allele can be dropped from the diplotype
  // without the report saying so.
  //
  // call_diplotype fills two allele slots and discards anything past them. Its
  // ranking only separates no_function from everything else, so a
  // normal-function allele takes a slot ahead of a decreased-function one.
  // CYP2D6 homozygous for *2 (normal), *10 (decreased) and *41 (decreased)
  // reports *2/*2, Normal Metabolizer: both decreased-function alleles vanish.
  // The phase-ambiguity guard doesn't catch it, because that only fires when a
  // heterozygous no-function allele is present.
  //
  // DPYD is unaffected: all four of its alleles are no-function or
  // decreased-function, so the ranking there is total. This is the
  // star-allele counterpart of the under-call PR #499 fixed for DPYD.
  if (!calls.includes(-1)) {
    const reported = diplotype.split("/");
    for (let i = 0; i < n; i++) {
      const effect = vs[i].effect;
      if (calls[i] > 0 && (effect === "no_function" || effect === "decreased_function")) {
        if (!reported.includes(vs[i].allele)) {
          broken = "noDetectedAlleleIsDroppedSilently";
          return;
        }
      }
    }
  }

  // FINDING 2. On partial coverage, a star-allele gene reports a definite
  // phenotype that full genotyping could overturn.
  //
  // When no variant is detected, call_diplotype appends "(n/m SNPs tested)"
  // and call_phenotype turns that into "Indeterminate (incomplete coverage)".
  // When a variant IS detected, the star-allele branch returns a bare
  // diplotype with no coverage note, so the untested SNPs disappear from the
  // report. CYP2C19 with only rs12248560 on the chip, homozygous *17, reports
  // Ultrarapid Metabolizer; the same patient could be a Poor Metabolizer on
  // *2/*2.
  //
  // DPYD already handles this: its branch keeps the coverage note unless the
  // two ranked alleles are enough to fix the call (PR #499, extended in #603).
  if (calls.includes(-1)) {
    let options: Copies[][] = [[]];
    for (const c of calls) {
      const next: Copies[][] = [];
      for (const prefix of options) {
        for (const x of c === -1 ? ([0, 1, 2] as Copies[]) : [c]) next.push([...prefix, x]);
      }
      options = next;
    }
    for (const full of options) {
      if (call(g, full).phenotype !== phenotype) {
        broken = "partialCoverageIsStable";
        return;
      }
    }
  }
};

export const noFindingRemains = () => broken === "";
