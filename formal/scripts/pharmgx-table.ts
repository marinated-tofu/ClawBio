// Enumerates every input of the pharmgx model and writes the model's answer
// for each one to pharmgx/expected.generated.json. The pytest conformance
// test (tests/formal/test_pharmgx_conformance.py) replays every row against
// the real Python. With --violations it lists every input that breaks one of
// the model's invariants, instead of only the first one TLC reports.
//
// Usage (Node 22.18+): node scripts/pharmgx-table.ts [--check | --violations]
import { readFileSync, writeFileSync } from "node:fs";
import { call, type Copies, type GeneName } from "../pharmgx/pharmgx.impl.ts";
import { GENES } from "../pharmgx/genes.generated.ts";

const OUT = new URL("../pharmgx/expected.generated.json", import.meta.url);

const inputs = (n: number): Copies[][] => {
  let out: Copies[][] = [[]];
  for (let i = 0; i < n; i++) out = out.flatMap((p) => ([-1, 0, 1, 2] as Copies[]).map((c) => [...p, c]));
  return out;
};

const rows = [];
for (const gene of Object.keys(GENES) as GeneName[]) {
  for (const calls of inputs(GENES[gene].variants.length)) {
    rows.push({ gene, calls, ...call(gene, calls) });
  }
}

const arg = process.argv[2];
if (arg === "--violations") {
  const severity: Record<string, number> = {};
  const completions = (calls: Copies[]) =>
    calls.reduce<Copies[][]>((acc, c) => acc.flatMap((p) => (c === -1 ? [0, 1, 2] : [c]).map((x) => [...p, x as Copies])), [[]]);
  for (const r of rows) {
    if (!r.calls.includes(-1) || r.phenotype.startsWith("Indeterminate")) continue;
    const others = new Set(completions(r.calls).map((f) => call(r.gene, f).phenotype));
    others.delete(r.phenotype);
    if (others.size) console.log(`${r.gene} ${JSON.stringify(r.calls)} -> ${r.phenotype}; full genotyping could give: ${[...others].join(" | ")}`);
  }
  for (const r of rows) {
    if (!r.calls.includes(-1) && r.phenotype.startsWith("Unknown")) console.log(`${r.gene} ${JSON.stringify(r.calls)} unmapped: ${r.diplotype}`);
  }
} else {
  const text = JSON.stringify(rows, null, 0).replaceAll("},{", "},\n{") + "\n";
  if (arg === "--check") {
    if (readFileSync(OUT, "utf8") !== text) {
      console.error("pharmgx/expected.generated.json is stale: run node scripts/pharmgx-table.ts");
      process.exit(1);
    }
  } else {
    writeFileSync(OUT, text);
    console.log(`wrote ${rows.length} rows`);
  }
}
