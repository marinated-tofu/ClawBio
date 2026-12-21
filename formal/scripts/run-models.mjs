// Runs every tla-ts model and proof in formal/ and checks each one's exit
// status against what manifest.json says it must be.
//
//   npm --prefix formal run check
//
// A model that must pass exits 0. A model that records a known finding must
// exit 12 (invariant violated): if it starts passing, the finding was fixed
// and the file has to move, so the suite fails and says so. The canary must
// also exit 12, which is what makes a passing run of the other models mean
// anything; see formal/pharmgx/canary.tla.ts.
//
// Needs Node 26: on Node 22, tla-ts hangs on a model that imports another
// file. See formal/README.md.

import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const FORMAL = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const manifest = JSON.parse(readFileSync(resolve(FORMAL, "manifest.json"), "utf8"));
const only = process.argv[2];

const STATUS = {
  0: "no violation",
  11: "deadlock",
  12: "invariant violated",
  13: "temporal property violated",
  14: "error thrown",
  3: "unproved obligations",
};

const cli = (args) =>
  spawnSync("npx", ["tla", ...args], { cwd: FORMAL, encoding: "utf8", env: process.env });

let failed = 0;
for (const entry of manifest.models) {
  if (only && !entry.file.includes(only)) continue;
  const args = entry.kind === "proof" ? ["tlapm", "--threads", "1", entry.file] : [entry.file, "-noTE"];
  const started = Date.now();
  const run = cli(args);
  const code = run.status ?? 1;
  const seconds = ((Date.now() - started) / 1000).toFixed(1);
  const ok = code === entry.expect;
  if (!ok) failed += 1;
  const got = STATUS[code] ?? `exit ${code}`;
  const want = STATUS[entry.expect] ?? `exit ${entry.expect}`;
  console.log(`${ok ? "ok  " : "FAIL"} ${entry.file} (${seconds}s) ${got}${ok ? "" : `, expected ${want}`}`);
  console.log(`     ${entry.why}`);
  if (!ok) {
    const output = `${run.stdout ?? ""}${run.stderr ?? ""}`.trimEnd();
    console.log(output.split("\n").map((line) => `     | ${line}`).join("\n"));
  }
}

if (failed > 0) {
  console.error(`\n${failed} of ${manifest.models.length} did not match the manifest.`);
  process.exit(1);
}
console.log(`\nAll ${manifest.models.length} matched the manifest.`);
