// A deliberately false rule, so a passing run of pharmgx.tla.ts means something.
//
// pharmgx.tla.ts records the first broken rule in its only state variable.
// When every rule holds, that variable never changes, the search ends with one
// state, and "No error has been found" would read the same whether the rules
// were checked or the action was never called at all. A vacuous pass is the
// standard way a model-checking suite goes quietly useless, so this file
// pins the enumeration down.
//
// The rule below is false for exactly one input, and that input is the last
// gene in the table at its deepest copy counts. TLA-ts has to call the action
// with that gene and those counts to find it. scripts/run-models.mjs expects
// exit 12 and fails the suite if this ever passes, which would mean the
// enumeration no longer reaches the whole input space and that
// pharmgx.tla.ts's pass is worthless.
//
// Run: npx tla pharmgx/canary.tla.ts -noTE   (from formal/)

import { call, type Copies, type GeneName } from "./pharmgx.impl.ts";
import { GENES } from "./genes.generated.ts";

type Calls = [Copies, Copies, Copies, Copies, Copies];

const NAMES = Object.keys(GENES) as GeneName[];
const LAST = NAMES[NAMES.length - 1];

let reachedDeepestInput = false;

export const evaluate = (g: GeneName, input: Calls) => {
  if (reachedDeepestInput) return;
  const n = GENES[g].variants.length;
  for (let i = n; i < 5; i++) if (input[i] !== -1) return;
  const calls = input.slice(0, n);
  // The phenotype call still has to run, so a crash in the shared code shows
  // up here too rather than being skipped.
  call(g, calls);
  if (g === LAST && calls.every((c) => c === 2)) reachedDeepestInput = true;
};

// False once the deepest input of the last gene is reached, which it must be.
export const neverReachesDeepestInput = () => !reachedDeepestInput;
