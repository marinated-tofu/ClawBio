#!/usr/bin/env python3
"""
ClawBio — VCF Annotator Skill
Annotates VCF variants using ClinVar, gnomAD, and Ensembl VEP REST APIs.
Ranks variants by predicted impact and generates a reproducibility bundle.

Usage:
    python vcf_annotator.py --input variants.vcf --output report/
    python vcf_annotator.py --demo --output /tmp/demo
"""

import argparse
import os
import csv
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

try:
    import cyvcf2
    HAS_CYVCF2 = True
except ImportError:
    HAS_CYVCF2 = False

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

# ── Constants ──────────────────────────────────────────────────────────────────
ENSEMBL_VEP_URL  = "https://rest.ensembl.org/vep/human/hgvs"
CLINVAR_API_URL  = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
GNOMAD_API_URL   = "https://gnomad.broadinstitute.org/api"
TOOL_NAME        = "ClawBio-VCFAnnotator"
TOOL_EMAIL       = os.environ.get("NCBI_TOOL_EMAIL", "clawbio@example.com")

IMPACT_RANK = {"HIGH": 1, "MODERATE": 2, "LOW": 3, "MODIFIER": 4, "UNKNOWN": 5}

DISCLAIMER = (
    "\n---\n*ClawBio VCF Annotator is a research tool. "
    "Not a clinical diagnostic device. "
    "Always consult a qualified geneticist for clinical decisions.*\n"
)

# ── Demo VCF data ──────────────────────────────────────────────────────────────
DEMO_VCF_CONTENT = """##fileformat=VCFv4.2
##reference=GRCh38
##FILTER=<ID=PASS,Description="All filters passed">
#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO
17\t43063931\trs55770810\tG\tA\t.\tPASS\t.
13\t32316461\trs80359550\tC\tT\t.\tPASS\t.
7\t117548628\trs113993960\tCTTT\tC\t.\tPASS\t.
19\t44908684\trs429358\tT\tC\t.\tPASS\t.
1\t11796321\trs1801133\tG\tA\t.\tPASS\t.
"""

DEMO_ANNOTATIONS = [
    {
        "chrom": "13",
        "pos": "32316461",
        "id": "rs80359550",
        "ref": "C",
        "alt": "T",
        "gene": "BRCA2",
        "consequence": "stop_gained",
        "impact": "HIGH",
        "clinvar_significance": "Pathogenic",
        "clinvar_condition": "Familial cancer of breast",
        "gnomad_af": 0.000004,
        "gnomad_af_afr": 0.0,
        "gnomad_af_eur": 0.000006,
        "hgvs": "NM_000059.4:c.9976A>T",
        "sift": "deleterious",
        "polyphen": "probably_damaging",
    },
    {
        "chrom": "7",
        "pos": "117548628",
        "id": "rs113993960",
        "ref": "CTTT",
        "alt": "C",
        "gene": "CFTR",
        "consequence": "frameshift_variant",
        "impact": "HIGH",
        "clinvar_significance": "Pathogenic",
        "clinvar_condition": "Cystic fibrosis",
        "gnomad_af": 0.021,
        "gnomad_af_afr": 0.0003,
        "gnomad_af_eur": 0.033,
        "hgvs": "NM_000492.4:c.1521_1523delCTT",
        "sift": "deleterious",
        "polyphen": "N/A",
    },
    {
        "chrom": "17",
        "pos": "43063931",
        "id": "rs55770810",
        "ref": "G",
        "alt": "A",
        "gene": "BRCA1",
        "consequence": "missense_variant",
        "impact": "MODERATE",
        "clinvar_significance": "Pathogenic",
        "clinvar_condition": "Hereditary breast and ovarian cancer syndrome",
        "gnomad_af": 0.000024,
        "gnomad_af_afr": None,
        "gnomad_af_eur": None,
        "hgvs": "NM_007294.4:c.5095C>T (p.Arg1699Trp)",
        "sift": "deleterious",
        "polyphen": "probably_damaging",
    },
    {
        "chrom": "19",
        "pos": "44908684",
        "id": "rs429358",
        "ref": "T",
        "alt": "C",
        "gene": "APOE",
        "consequence": "missense_variant",
        "impact": "MODERATE",
        "clinvar_significance": "Risk factor",
        "clinvar_condition": "Alzheimer disease",
        "gnomad_af": 0.147,
        "gnomad_af_afr": 0.232,
        "gnomad_af_eur": 0.143,
        "hgvs": "NM_000041.4:c.388T>C",
        "sift": "tolerated",
        "polyphen": "benign",
    },
    {
        "chrom": "1",
        "pos": "11796321",
        "id": "rs1801133",
        "ref": "G",
        "alt": "A",
        "gene": "MTHFR",
        "consequence": "missense_variant",
        "impact": "MODERATE",
        "clinvar_significance": "Benign/Likely benign",
        "clinvar_condition": "Homocystinuria",
        "gnomad_af": 0.312,
        "gnomad_af_afr": 0.198,
        "gnomad_af_eur": 0.367,
        "hgvs": "NM_005957.5:c.665C>T",
        "sift": "tolerated",
        "polyphen": "benign",
    },
]


# ── VCF parser ─────────────────────────────────────────────────────────────────

def parse_vcf(vcf_path: Path) -> list[dict]:
    """Parse a VCF file. Uses cyvcf2 if available, falls back to stdlib."""
    fixed_columns = ["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO"]
    header = None
    variants = []
    with open(vcf_path, encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            error_prefix = f"not valid VCF at line {line_number}: "
            if line.startswith("##") and header is None:
                continue
            parts = line.split("\t")
            if line.startswith("#"):
                if header is not None or parts[:8] != fixed_columns:
                    raise ValueError(error_prefix + "expected the eight tab-delimited fixed columns")
                if len(parts) > 8 and (parts[8] != "FORMAT" or not all(parts[8:])):
                    raise ValueError(error_prefix + "expected FORMAT and nonempty sample columns")
                header = parts
                continue
            if header is None:
                raise ValueError(error_prefix + "record before #CHROM column header")
            if len(parts) != len(header):
                raise ValueError(error_prefix + f"expected {len(header)} tab-delimited columns")
            if any(not cell.strip() for cell in parts):
                raise ValueError(error_prefix + "empty field; use '.' for missing values")
            if not parts[1].isascii() or not parts[1].isdigit():
                raise ValueError(error_prefix + "POS must be an integer")
            variants.append({
                "chrom": parts[0].replace("chr", ""),
                "pos":   parts[1],
                "id":    parts[2] if parts[2] != "." else "",
                "ref":   parts[3],
                "alt":   parts[4],
            })
    if header is None:
        raise ValueError("not valid VCF at EOF: missing #CHROM column header")

    # Validate the entire file before invoking the optional backend.
    if HAS_CYVCF2 and variants:
        variants = []
        reader = cyvcf2.VCF(str(vcf_path))
        try:
            for v in reader:
                variants.append({
                    "chrom": str(v.CHROM).replace("chr", ""),
                    "pos":   str(v.POS),
                    "id":    v.ID or "",
                    "ref":   v.REF,
                    "alt":   v.ALT[0] if v.ALT else ".",
                })
        finally:
            reader.close()
    return variants


# ── Ensembl VEP ────────────────────────────────────────────────────────────────

def annotate_vep(variant: dict) -> dict:
    """Query Ensembl VEP REST API for a single variant."""
    chrom = variant["chrom"]
    pos   = variant["pos"]
    ref   = variant["ref"]
    alt   = variant["alt"]

    # Build HGVS notation for SNVs
    hgvs = f"{chrom}:g.{pos}{ref}>{alt}"
    url  = f"https://rest.ensembl.org/vep/human/hgvs/{urllib.parse.quote(hgvs)}"
    headers_str = "application/json"

    result = {
        "gene": "Unknown",
        "consequence": "unknown",
        "impact": "UNKNOWN",
        "hgvs": hgvs,
        "sift": "N/A",
        "polyphen": "N/A",
        "vep_status": "failed: no response",
    }

    try:
        req = urllib.request.Request(
            url,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        if data and isinstance(data, list):
            hit = data[0]
            tcs = hit.get("transcript_consequences", [{}])
            tc  = tcs[0] if tcs else {}
            result["gene"]        = tc.get("gene_symbol", "Unknown")
            result["consequence"] = tc.get("consequence_terms", ["unknown"])[0]
            result["impact"]      = tc.get("impact", "UNKNOWN")
            result["hgvs"]        = hit.get("id", hgvs)
            result["sift"]        = tc.get("sift_prediction", "N/A")
            result["polyphen"]    = tc.get("polyphen_prediction", "N/A")
            result["vep_status"]  = "ok"
        else:
            result["vep_status"] = "failed: empty annotation"
        time.sleep(0.1)  # Ensembl rate limit
    except Exception as exc:
        result["vep_status"] = f"failed: {type(exc).__name__}"
        print(f"  [warn] VEP failed for {hgvs}: {type(exc).__name__}: {exc}", file=sys.stderr)

    return result


# ── ClinVar ────────────────────────────────────────────────────────────────────

def lookup_clinvar(rsid: str) -> dict:
    """Look up ClinVar significance for an rsID."""
    result = {"clinvar_significance": "Not found", "clinvar_condition": "",
              "clinvar_status": "failed: no response"}
    if not rsid:
        # No rsID to search with: no query is made. "Not found" here is the
        # absence of a question, not a ClinVar answer.
        result["clinvar_status"] = "not_attempted: no rsID"
        return result

    params = urllib.parse.urlencode({
        "db":      "clinvar",
        "term":    rsid,
        "retmax":  1,
        "retmode": "json",
        "tool":    TOOL_NAME,
        "email":   TOOL_EMAIL,
    })
    try:
        url = f"{CLINVAR_API_URL}?{params}"
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        ids = data.get("esearchresult", {}).get("idlist", [])
        if ids:
            result["clinvar_significance"] = "Found in ClinVar"
        result["clinvar_status"] = "ok"
        time.sleep(0.34)
    except Exception as exc:
        result["clinvar_status"] = f"failed: {type(exc).__name__}"
        print(f"  [warn] ClinVar lookup failed for {rsid}: {type(exc).__name__}: {exc}", file=sys.stderr)

    return result


# ── gnomAD ─────────────────────────────────────────────────────────────────────

def lookup_gnomad(chrom: str, pos: str, ref: str, alt: str) -> dict:
    """Query gnomAD GraphQL API for allele frequency."""
    result = {"gnomad_af": None, "gnomad_af_afr": None, "gnomad_af_eur": None,
              "gnomad_status": "failed: no response"}
    query = """
    query($variantId: String!) {
      variant(variantId: $variantId, dataset: gnomad_r4) {
        genome { af
          populations { id af }
        }
      }
    }
    """
    variant_id = f"{chrom}-{pos}-{ref}-{alt}"
    payload = json.dumps({
        "query": query,
        "variables": {"variantId": variant_id}
    }).encode()

    try:
        req = urllib.request.Request(
            GNOMAD_API_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        genome = (data.get("data", {}).get("variant") or {}).get("genome") or {}
        result["gnomad_af"] = genome.get("af")
        pops = genome.get("populations", [])
        for pop in pops:
            if pop["id"] == "afr":
                result["gnomad_af_afr"] = pop["af"]
            elif pop["id"] == "nfe":
                result["gnomad_af_eur"] = pop["af"]
        result["gnomad_status"] = "ok"
        time.sleep(0.2)
    except Exception as exc:
        result["gnomad_status"] = f"failed: {type(exc).__name__}"
        print(f"  [warn] gnomAD lookup failed for {variant_id}: {type(exc).__name__}: {exc}", file=sys.stderr)

    return result


# ── Lookup completeness ────────────────────────────────────────────────────────

LOOKUP_SOURCES = ("vep", "clinvar", "gnomad")
LOOKUP_LABELS = {"vep": "VEP", "clinvar": "ClinVar", "gnomad": "gnomAD"}


def summarize_lookups(variants: list[dict]) -> dict[str, dict[str, int]]:
    """Per source, how many lookups succeeded, failed, or were never attempted.

    A variant carrying no ``<source>_status`` key was not fetched by this run
    (the curated demo set), so it counts as complete: there is nothing to
    withhold. Live annotation always records a status for every variant.
    """
    summary: dict[str, dict[str, int]] = {}
    for source in LOOKUP_SOURCES:
        counts = {"ok": 0, "failed": 0, "not_attempted": 0}
        for variant in variants:
            kind = str(variant.get(f"{source}_status", "ok")).split(":", 1)[0]
            counts[kind if kind in counts else "failed"] += 1
        summary[source] = counts
    return summary


def lookups_are_complete(counts: dict[str, int], total: int) -> bool:
    """True when every variant got an answer from this source."""
    return counts["ok"] == total


# ── Full annotation pipeline ───────────────────────────────────────────────────

def annotate_variants(variants: list[dict]) -> list[dict]:
    """Run full annotation pipeline for a list of variants."""
    annotated = []
    for i, v in enumerate(variants, 1):
        print(f"  Annotating variant {i}/{len(variants)}: "
              f"{v['chrom']}:{v['pos']} {v['ref']}>{v['alt']}")

        ann = {**v}
        vep    = annotate_vep(v)
        clinvar = lookup_clinvar(v.get("id", ""))
        gnomad  = lookup_gnomad(v["chrom"], v["pos"], v["ref"], v["alt"])

        ann.update(vep)
        ann.update(clinvar)
        ann.update(gnomad)
        annotated.append(ann)

    # Sort by impact rank
    annotated.sort(key=lambda x: IMPACT_RANK.get(x.get("impact", "UNKNOWN"), 5))
    return annotated


# ── Report generation ──────────────────────────────────────────────────────────

def generate_report(
    variants: list[dict],
    output_dir: Path,
    input_label: str = "input.vcf",
) -> None:
    """Write markdown report, JSON, CSV, and reproducibility bundle."""
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)
    (output_dir / "reproducibility").mkdir(exist_ok=True)

    now   = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total = len(variants)
    high  = sum(1 for v in variants if v.get("impact") == "HIGH")
    mod   = sum(1 for v in variants if v.get("impact") == "MODERATE")
    low   = sum(1 for v in variants if v.get("impact") == "LOW")
    path_count = sum(
        1 for v in variants
        if "pathogenic" in v.get("clinvar_significance", "").lower()
    )

    # A count of HIGH-impact variants is a count over successful VEP lookups; a
    # count of ClinVar Pathogenic calls is a count over successful ClinVar
    # queries. Where a lookup failed or was never made, the variant is neither
    # in nor out of the count, so the count is withheld rather than reported as
    # a negative finding.
    lookups = summarize_lookups(variants)
    vep_complete = lookups_are_complete(lookups["vep"], total)
    clinvar_complete = lookups_are_complete(lookups["clinvar"], total)

    def _count(value, complete):
        return str(value) if complete else "withheld"

    def _shortfall(source, noun):
        counts = lookups[source]
        parts = []
        if counts["failed"]:
            parts.append(f"{counts['failed']}/{total} {noun} lookups failed")
        if counts["not_attempted"]:
            parts.append(
                f"{counts['not_attempted']}/{total} {noun} lookups were not attempted")
        return parts

    shortfalls = [
        part for source in LOOKUP_SOURCES
        for part in _shortfall(source, LOOKUP_LABELS[source])
    ]

    if vep_complete and clinvar_complete:
        summary_text = (
            f"Annotated {total} variants against Ensembl VEP, ClinVar, and gnomAD. "
            f"{high} variant(s) carry HIGH impact consequences. "
            f"{path_count} variant(s) are classified as Pathogenic or Likely Pathogenic "
            f"in ClinVar. Variants are ranked by predicted functional impact below."
        )
    else:
        withheld = [
            name for name, complete in
            (("impact", vep_complete), ("ClinVar significance", clinvar_complete))
            if not complete
        ]
        summary_text = (
            f"Annotation of {total} variants was incomplete: "
            + "; ".join(shortfalls)
            + f". The {' and '.join(withheld)} count(s) are therefore withheld: a "
            "variant whose lookup did not return is neither inside nor outside "
            "such a count. Each variant is listed below with whatever its lookups "
            "did return."
        )

    # ── report.md ──
    lines = [
        "# 🦖 ClawBio VCF Annotator Report",
        "",
        f"**Input**: {input_label}  ",
        f"**Date**: {now}  ",
        f"**Total variants**: {total}  ",
        f"**HIGH impact**: {_count(high, vep_complete)} | "
        f"**MODERATE**: {_count(mod, vep_complete)} | "
        f"**LOW**: {_count(low, vep_complete)}<br>",
        f"**ClinVar Pathogenic/Likely Pathogenic**: "
        f"{_count(path_count, clinvar_complete)}",
        "",
        "---",
        "",
        "## Summary",
        "",
        summary_text,
        "",
        "---",
        "",
        "## Lookup Status",
        "",
        "| Source | Answered | Failed | Not attempted |",
        "|--------|----------|--------|---------------|",
        *[f"| {LOOKUP_LABELS[source]} | "
          f"{lookups[source]['ok']} | {lookups[source]['failed']} | "
          f"{lookups[source]['not_attempted']} |"
          for source in LOOKUP_SOURCES],
        "",
        "---",
        "",
        "## Variant Table",
        "",
        "| # | Gene | Variant | Consequence | Impact | ClinVar | gnomAD AF |",
        "|---|------|---------|-------------|--------|---------|-----------|",
    ]

    for i, v in enumerate(variants, 1):
        af = v.get("gnomad_af")
        af_str = f"{af:.6f}" if af is not None else "N/A"
        sig = v.get("clinvar_significance", "Not found")
        lines.append(
            f"| {i} | {v.get('gene','?')} | "
            f"{v['chrom']}:{v['pos']} {v['ref']}>{v['alt']} | "
            f"{v.get('consequence','?')} | "
            f"**{v.get('impact','?')}** | "
            f"{sig} | "
            f"{af_str} |"
        )

    lines += ["", "---", "", "## Detailed Annotations", ""]

    for i, v in enumerate(variants, 1):
        af     = v.get("gnomad_af")
        af_afr = v.get("gnomad_af_afr")
        af_eur = v.get("gnomad_af_eur")
        lines += [
            f"### {i}. {v.get('gene','Unknown')} — "
            f"{v['chrom']}:{v['pos']} {v['ref']}>{v['alt']}",
            "",
            f"| Field | Value |",
            f"|-------|-------|",
            f"| **rsID** | {v.get('id') or 'N/A'} |",
            f"| **HGVS** | {v.get('hgvs','N/A')} |",
            f"| **Consequence** | {v.get('consequence','N/A')} |",
            f"| **Impact** | {v.get('impact','N/A')} |",
            f"| **SIFT** | {v.get('sift','N/A')} |",
            f"| **PolyPhen** | {v.get('polyphen','N/A')} |",
            f"| **ClinVar** | {v.get('clinvar_significance','Not found')} |",
            f"| **ClinVar Condition** | {v.get('clinvar_condition','N/A')} |",
            f"| **gnomAD AF (global)** | "
            f"{'%.6f' % af if af is not None else 'N/A'} |",
            f"| **gnomAD AF (AFR)** | "
            f"{'%.6f' % af_afr if af_afr is not None else 'N/A'} |",
            f"| **gnomAD AF (EUR)** | "
            f"{'%.6f' % af_eur if af_eur is not None else 'N/A'} |",
            "",
        ]

    lines += ["---", DISCLAIMER]

    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")

    # ── results.json ──
    (output_dir / "results.json").write_text(
        json.dumps(variants, indent=2), encoding="utf-8"
    )

    # ── tables/variants.csv ──
    csv_fields = [
        "chrom","pos","id","ref","alt","gene","consequence","impact",
        "hgvs","sift","polyphen","clinvar_significance","clinvar_condition",
        "gnomad_af","gnomad_af_afr","gnomad_af_eur",
    ]
    csv_path = output_dir / "tables" / "variants.csv"
    if HAS_PANDAS:
        df = pd.DataFrame(variants)
        # Keep only known columns that exist
        existing = [c for c in csv_fields if c in df.columns]
        df[existing].to_csv(csv_path, index=False)
    else:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(variants)

    # ── reproducibility bundle ──
    commands = f"""#!/usr/bin/env bash
# ClawBio VCF Annotator — portable reproducibility bundle
# Generated: {now}
# Input: {input_label}
#
# How to replay:
#   bash reproducibility/commands.sh
# from anywhere inside the repository clone.

set -euo pipefail

# ── Locate repo root ──────────────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
REPO_ROOT="$SCRIPT_DIR"
while [[ ! -d "$REPO_ROOT/skills" && "$REPO_ROOT" != "/" ]]; do
  REPO_ROOT="$(dirname "$REPO_ROOT")"
done
if [[ ! -d "$REPO_ROOT/skills" ]]; then
  echo "ERROR: Could not locate repo root (no skills/ directory found)" >&2
  exit 1
fi

# ── Replay command ────────────────────────────────────────────────────────────
python "$REPO_ROOT/skills/vcf-annotator/vcf_annotator.py" \\
    --input "{input_label}" \\
    --output "./vcf_report"
"""
    (output_dir / "reproducibility" / "commands.sh").write_text(commands)

    env_yml = f"""name: clawbio-vcf-annotator
channels:
  - defaults
dependencies:
  - python=3.12
  - pip
# Generated: {now}
# No extra packages required — uses only Python stdlib
"""
    (output_dir / "reproducibility" / "environment.yml").write_text(env_yml)

    # ── SHA-256 checksums ──
    checksums = {}
    for fpath in output_dir.rglob("*"):
        if fpath.is_file() and "checksums" not in fpath.name:
            h = hashlib.sha256(fpath.read_bytes()).hexdigest()
            checksums[str(fpath.relative_to(output_dir))] = h
    checksum_lines = "\n".join(f"{h}  {f}" for f, h in checksums.items())
    (output_dir / "reproducibility" / "checksums.sha256").write_text(checksum_lines)

    print(f"\n✅ Report: {output_dir}/report.md")
    print(f"📊 {total} variants | HIGH: {high} | Pathogenic: {path_count}")
    print(f"🔒 Checksums: {output_dir}/reproducibility/checksums.sha256")


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="ClawBio VCF Annotator — variant annotation with ClinVar, gnomAD, VEP"
    )
    parser.add_argument("--input",  type=str, help="Input VCF file path")
    parser.add_argument("--output", type=str, default="vcf_report", help="Output directory")
    parser.add_argument("--demo",   action="store_true", help="Run with built-in demo data")
    args = parser.parse_args()

    if not args.demo and not args.input:
        parser.error("Provide --input or use --demo")

    output_dir = Path(args.output)

    if args.demo:
        print("🦖 ClawBio VCF Annotator — DEMO MODE")
        print("   Using built-in demo variants (no network calls)")
        variants    = DEMO_ANNOTATIONS
        input_label = "demo_variants.vcf"
    else:
        print("🦖 ClawBio VCF Annotator")
        vcf_path = Path(args.input)
        if not vcf_path.exists():
            print(f"ERROR: File not found: {vcf_path}", file=sys.stderr)
            sys.exit(1)
        print(f"   Input : {vcf_path}")
        print(f"   Output: {output_dir}")
        print()

        print("📂 Parsing VCF …")
        try:
            raw_variants = parse_vcf(vcf_path)
        except (OSError, UnicodeError) as exc:
            print(f"ERROR: could not read VCF: {exc}", file=sys.stderr)
            sys.exit(1)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            sys.exit(1)
        if not raw_variants:
            print("ERROR: no variant records in input", file=sys.stderr)
            sys.exit(1)
        print(f"   Found {len(raw_variants)} variants")

        print("🔬 Annotating with VEP + ClinVar + gnomAD …")
        variants    = annotate_variants(raw_variants)
        input_label = str(vcf_path)

    print("\n📝 Generating report …")
    generate_report(variants, output_dir, input_label)

    # An incomplete annotation is a failed run, whatever the report says: exit
    # non-zero so a caller or pipeline cannot read the withheld counts as zero.
    lookups = summarize_lookups(variants)
    incomplete = [
        source for source in LOOKUP_SOURCES
        if not lookups_are_complete(lookups[source], len(variants))
    ]
    if incomplete:
        for source in incomplete:
            counts = lookups[source]
            print(
                f"ERROR: {source} annotation incomplete: {counts['ok']} answered, "
                f"{counts['failed']} failed, {counts['not_attempted']} not attempted "
                f"of {len(variants)} variants",
                file=sys.stderr,
            )
        sys.exit(1)


if __name__ == "__main__":
    main()
