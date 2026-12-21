// A line-for-line TypeScript mirror of call_diplotype and call_phenotype in
// skills/pharmgx-reporter/pharmgx_reporter.py, for star-allele genes and DPYD.
//
// The model works on alt-allele copy counts instead of raw genotype strings:
// -1 means the SNP is not on the chip, 0/1/2 is the number of alt alleles.
// tests/formal/test_pharmgx_conformance.py feeds the same inputs to the real
// Python, as genotype strings, and requires byte-identical output, so any
// drift between this file and the Python fails CI.

import { GENES } from "./genes.generated.ts";

export type GeneName = keyof typeof GENES;
export type Copies = -1 | 0 | 1 | 2;

interface Hit {
  rsid: string;
  allele: string;
  copies: number;
  effect: string;
}

// Python: sorted(..., key=lambda a: a[1] != "no_function"), a stable sort.
const noFunctionFirst = <T extends { effect: string }>(items: T[]): T[] => {
  const first: T[] = [];
  const rest: T[] = [];
  for (const item of items) {
    if (item.effect === "no_function") first.push(item);
    else rest.push(item);
  }
  return [...first, ...rest];
};

export const callDiplotype = (gene: GeneName, calls: Copies[]): string => {
  const g = GENES[gene];
  const n = g.variants.length;
  let tested = 0;
  for (let i = 0; i < n; i++) if (calls[i] !== -1) tested += 1;
  if (tested === 0) return "NOT_TESTED";

  const detected: Hit[] = [];
  for (let i = 0; i < n; i++) {
    const c = calls[i];
    if (c > 0) {
      const v = g.variants[i];
      detected.push({ rsid: v.rsid, allele: v.allele, copies: c, effect: v.effect });
    }
  }
  const coverage = `(${tested}/${n} SNPs tested)`;

  if (g.kind === "dpyd") {
    if (detected.length === 0) {
      return tested === n ? "Normal/Normal" : `Normal/Normal ${coverage}`;
    }
    const copies: { allele: string; effect: string }[] = [];
    for (const v of detected) for (let k = 0; k < v.copies; k++) copies.push({ allele: v.allele, effect: v.effect });
    const ranked = noFunctionFirst(copies).slice(0, 2);
    let diplotype = ranked.map((a) => a.allele).join("/");
    if (ranked.length === 1) diplotype = `Normal/${diplotype}`;
    if (tested < n && !(ranked.length === 2 && ranked[0].effect === "no_function")) {
      diplotype += ` ${coverage}`;
    }
    return diplotype;
  }

  if (detected.length === 0) {
    return tested === n ? `${g.ref}/${g.ref}` : `${g.ref}/${g.ref} ${coverage}`;
  }

  const sorted = noFunctionFirst(detected);
  const het = sorted.filter((v) => v.copies === 1);
  if (het.length >= 2 && het.some((v) => v.effect === "no_function")) {
    return `Indeterminate (phase ambiguity: ${het.map((v) => `${v.allele}(${v.rsid})`).join(" + ")})`;
  }

  const a1: string[] = [];
  const a2: string[] = [];
  for (const v of sorted) {
    if (v.copies === 2) {
      a1.push(v.allele);
      a2.push(v.allele);
    } else if (v.copies === 1) {
      if (a1.length === 0) a1.push(v.allele);
      else if (a2.length === 0) a2.push(v.allele);
    }
  }
  const x = a1.length > 0 ? a1[0] : g.ref;
  const y = a2.length > 0 ? a2[0] : g.ref;
  return x < y ? `${x}/${y}` : `${y}/${x}`;
};

export const callPhenotype = (gene: GeneName, diplotype: string): string => {
  if (diplotype === "NOT_TESTED") return "Indeterminate (not genotyped)";
  if (diplotype.startsWith("Indeterminate")) return diplotype;
  const g = GENES[gene];
  const norm = diplotype.toUpperCase();
  const paren = norm.indexOf("(");
  if (paren >= 0 && norm.includes("SNPS TESTED")) {
    const inner = norm.slice(paren + 1);
    const slash = inner.indexOf("/");
    const space = inner.indexOf(" ");
    const t = Number(inner.slice(0, slash));
    const total = Number(inner.slice(slash + 1, space));
    if (t < total) return `Indeterminate (incomplete coverage: ${t}/${total} SNPs tested)`;
  }
  const matchStr = (paren >= 0 ? norm.slice(0, paren) : norm).trim();
  for (const [desc, conds] of g.phenotypes) {
    for (const cond of conds) {
      if (matchStr === cond.toUpperCase()) return desc;
      const parts = cond.split("/");
      if (parts.length === 2 && matchStr === `${parts[1]}/${parts[0]}`.toUpperCase()) return desc;
    }
  }
  return `Unknown (unmapped diplotype: ${diplotype})`;
};

export const call = (gene: GeneName, calls: Copies[]) => {
  const diplotype = callDiplotype(gene, calls);
  return { diplotype, phenotype: callPhenotype(gene, diplotype) };
};
