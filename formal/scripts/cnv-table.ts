// Enumerates the cnv-acmg combining model's input space and writes each
// input's score and classification to cnv-acmg/expected.generated.json.
// tests/formal/test_cnv_acmg_conformance.py replays every row through the
// real score_cnv and classify_score.
//
// Usage (Node 22.18+): node scripts/cnv-table.ts [--check]
import { readFileSync, writeFileSync } from "node:fs";
import { classify, score, type Inheritance, type Section2 } from "../cnv-acmg/combine.impl.ts";

const OUT = new URL("../cnv-acmg/expected.generated.json", import.meta.url);
const GENES = [0, 24, 25, 34, 35, 49, 50];
const CASE = [-200, -90, -10, 0, 10, 90, 200];
const SECTION2: Section2[] = ["none", "benign_container", "complete", "partial_lof", "partial_uncertain"];
const INHERITANCE: Inheritance[] = ["unknown", "de_novo", "inherited_unaffected"];

const rows = [];
for (const cnvType of ["loss", "gain"] as const)
  for (const section2 of SECTION2)
      for (const genes of GENES)
        for (const casePoints of CASE)
          for (const inheritance of INHERITANCE) {
            const input = { cnvType, section2, genes, casePoints, inheritance };
            const total = score(input);
            rows.push({ ...input, score: total, classification: classify(total) });
          }

const text = JSON.stringify(rows, null, 0).replaceAll("},{", "},\n{") + "\n";
if (process.argv[2] === "--check") {
  if (readFileSync(OUT, "utf8") !== text) {
    console.error("cnv-acmg/expected.generated.json is stale: run node scripts/cnv-table.ts");
    process.exit(1);
  }
} else {
  writeFileSync(OUT, text);
  console.log(`wrote ${rows.length} rows`);
}
