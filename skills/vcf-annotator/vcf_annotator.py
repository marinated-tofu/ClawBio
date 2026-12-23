#!/usr/bin/env python3
"""
ClawBio — VCF Annotator Skill
Annotates the variants of a small VCF with Ensembl VEP, which also carries ClinVar and gnomAD.
Ranks them by predicted impact and writes a reproducibility bundle. Standard library only.

Usage:
    python vcf_annotator.py --input variants.vcf --output report/
    python vcf_annotator.py --input variants.vcf --vep-json vep.json --output report/
    python vcf_annotator.py --demo --output /tmp/demo
"""

import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

try:
    import cyvcf2
    HAS_CYVCF2 = True
except ImportError:
    HAS_CYVCF2 = False

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.checksums import sha256_file  # noqa: E402
from clawbio.common.report import skill_version, write_result_json  # noqa: E402
from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

# ── Constants ──────────────────────────────────────────────────────────────────
# The main host serves GRCh38 only and ignores an `assembly` parameter; GRCh37 has its own host.
VEP_HOSTS = {"GRCh38": "https://rest.ensembl.org", "GRCh37": "https://grch37.rest.ensembl.org"}
VEP_PATH = "/vep/homo_sapiens/region?hgvs=1&canonical=1&mane=1&variant_class=1&af=1&af_gnomade=1&af_gnomadg=1"
BATCH_SIZE = 200  # the endpoint's own limit
VERSION = skill_version(__file__)

IMPACT_RANK = {"HIGH": 1, "MODERATE": 2, "LOW": 3, "MODIFIER": 4, "UNKNOWN": 5}
NOT_ANNOTATED = "Not annotated"
NOT_IN_CLINVAR = "Not in ClinVar"

# Lengths of a few chromosomes, to recognise the build from ##contig lines.
CONTIG_LENGTHS = {
    "GRCh37": {"1": 249250621, "2": 243199373, "13": 115169878, "17": 81195210, "X": 155270560},
    "GRCh38": {"1": 248956422, "2": 242193529, "13": 114364328, "17": 83257441, "X": 156040895},
}

DISCLAIMER = (
    "\n---\n*ClawBio VCF Annotator is a research tool. "
    "Not a clinical diagnostic device. "
    "Always consult a qualified geneticist for clinical decisions.*\n"
)

# ── Demo VCF data ──────────────────────────────────────────────────────────────
# Alleles, ClinVar and gnomAD read from MyVariant.info and Ensembl VEP on 2026-12-23.
DEMO_VCF_CONTENT = """##fileformat=VCFv4.2
##reference=GRCh38
##FILTER=<ID=PASS,Description="All filters passed">
#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO
17\t43063931\trs55770810\tG\tA\t.\tPASS\t.
13\t32340300\trs80359550\tGT\tG\t.\tPASS\t.
7\t117559590\trs113993960\tATCT\tA\t.\tPASS\t.
19\t44908684\trs429358\tT\tC\t.\tPASS\t.
1\t11796321\trs1801133\tG\tA\t.\tPASS\t.
"""

DEMO_ANNOTATIONS = [
    {
        "chrom": "13", "pos": "32340300", "id": "rs80359550", "ref": "GT", "alt": "G",
        "gene": "BRCA2", "consequence": "frameshift_variant", "impact": "HIGH",
        "clinvar_significance": "Pathogenic",
        "gnomad_af": 0.000291185, "gnomad_af_afr": None, "gnomad_af_eur": None,
        "hgvs": "ENST00000380152.8:c.5946del (p.Ser1982ArgfsTer22)", "sift": "N/A", "polyphen": "N/A",
        "zygosity": "", "status": "ok",
    },
    {
        "chrom": "17", "pos": "43063931", "id": "rs55770810", "ref": "G", "alt": "A",
        "gene": "BRCA1", "consequence": "missense_variant", "impact": "MODERATE",
        "clinvar_significance": "Pathogenic",
        "gnomad_af": 0.0000238814, "gnomad_af_afr": None, "gnomad_af_eur": None,
        "hgvs": "NM_007294.4:c.5095C>T (p.Arg1699Trp)", "sift": "deleterious", "polyphen": "possibly_damaging",
        "zygosity": "", "status": "ok",
    },
    {
        "chrom": "7", "pos": "117559590", "id": "rs113993960", "ref": "ATCT", "alt": "A",
        "gene": "CFTR", "consequence": "inframe_deletion", "impact": "MODERATE",
        "clinvar_significance": "Pathogenic",
        "gnomad_af": 0.00789017, "gnomad_af_afr": None, "gnomad_af_eur": None,
        "hgvs": "NM_000492.4:c.1521_1523del (p.Phe508del)", "sift": "N/A", "polyphen": "N/A",
        "zygosity": "", "status": "ok",
    },
    {
        "chrom": "19", "pos": "44908684", "id": "rs429358", "ref": "T", "alt": "C",
        "gene": "APOE", "consequence": "missense_variant", "impact": "MODERATE",
        "clinvar_significance": "Conflicting classifications of pathogenicity; other; risk factor",
        "gnomad_af": 0.157101, "gnomad_af_afr": None, "gnomad_af_eur": None,
        "hgvs": "NM_000041.4:c.388T>C (p.Cys130Arg)", "sift": "N/A", "polyphen": "N/A",
        "zygosity": "", "status": "ok",
    },
    {
        "chrom": "1", "pos": "11796321", "id": "rs1801133", "ref": "G", "alt": "A",
        "gene": "MTHFR", "consequence": "missense_variant", "impact": "MODERATE",
        "clinvar_significance": "Conflicting classifications of pathogenicity; drug response",
        "gnomad_af": 0.314859, "gnomad_af_afr": None, "gnomad_af_eur": None,
        "hgvs": "NM_005957.5:c.665C>T (p.Ala222Val)", "sift": "N/A", "polyphen": "N/A",
        "zygosity": "", "status": "ok",
    },
]


# ── VCF parser ─────────────────────────────────────────────────────────────────

def parse_vcf(vcf_path: Path) -> list[dict]:
    """Parse a VCF file into one dict per ALT allele. Uses cyvcf2 if available."""
    fixed_columns = ["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO"]
    header = None
    variants = []

    def add(chrom: str, pos: str, rsid: str, ref: str, alts: list[str]) -> None:
        for alt in alts:
            if alt not in (".", "<NON_REF>", "<*>"):  # no variant was seen at this site
                variants.append({"chrom": chrom.removeprefix("chr"), "pos": pos, "id": rsid, "ref": ref, "alt": alt})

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
            add(parts[0], parts[1], parts[2] if parts[2] != "." else "", parts[3], parts[4].split(","))
    if header is None:
        raise ValueError("not valid VCF at EOF: missing #CHROM column header")

    # Validate the entire file before invoking the optional backend.
    if HAS_CYVCF2 and variants:
        variants = []
        reader = cyvcf2.VCF(str(vcf_path))
        try:
            for v in reader:
                add(str(v.CHROM), str(v.POS), v.ID or "", v.REF, list(v.ALT))
        finally:
            reader.close()
    return variants


def zygosity(gt: str, alt_index: int) -> str:
    """het, hom, hemi, not_carried or no_call for one ALT allele of a GT value."""
    alleles = re.split(r"[/|]", gt)
    if any(not a.isdigit() for a in alleles):
        return "no_call"
    copies = alleles.count(str(alt_index))
    if copies == 0:
        return "not_carried"
    if len(alleles) == 1:
        return "hemi"
    return "hom" if copies == len(alleles) else "het"


def read_context(vcf_path: Path) -> tuple[str | None, dict[tuple[str, str, str, str], dict]]:
    """Return (genome build named by the header, {(chrom, pos, ref, alt): genotype and FILTER})."""
    builds: set[str] = set()
    calls: dict[tuple[str, str, str, str], dict] = {}
    has_samples = False
    with open(vcf_path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line.startswith("##"):
                lowered = line.lower()
                if lowered.startswith("##reference") or "assembly=" in lowered:
                    if re.search(r"grch38|hg38|hs38|b38", lowered):
                        builds.add("GRCh38")
                    elif re.search(r"grch37|hg19|hs37|b37", lowered):
                        builds.add("GRCh37")
                contig = re.match(r"##contig=<.*?ID=(?:chr)?([^,>]+).*?length=(\d+)", line)
                if contig:
                    builds.update(b for b, sizes in CONTIG_LENGTHS.items() if sizes.get(contig[1]) == int(contig[2]))
                continue
            parts = line.split("\t")
            if line.startswith("#"):
                has_samples = len(parts) > 9
                continue
            sample = dict(zip(parts[8].split(":"), parts[9].split(":"))) if has_samples else {}
            for index, alt in enumerate(parts[4].split(","), 1):
                calls[(parts[0].removeprefix("chr"), parts[1], parts[3], alt)] = {
                    "zygosity": zygosity(sample["GT"], index) if sample.get("GT") else "",
                    "filter": "" if parts[6] in ("PASS", ".") else parts[6],
                }
    if len(builds) > 1:
        raise ValueError("the VCF header names both GRCh37 and GRCh38")
    return (builds.pop() if builds else None), calls


# ── Ensembl VEP ────────────────────────────────────────────────────────────────

def minimal_alleles(pos: int, ref: str, alt: str) -> tuple[int, str, str]:
    """Drop shared trailing then leading bases, so REF=CTT ALT=CT is a one-base deletion."""
    ref, alt = ref.upper(), alt.upper()
    while len(ref) > 1 and len(alt) > 1 and ref[-1] == alt[-1]:
        ref, alt = ref[:-1], alt[:-1]
    while ref and alt and ref[0] == alt[0]:
        pos, ref, alt = pos + 1, ref[1:], alt[1:]
    return pos, ref, alt


def vep_region(variant: dict) -> str:
    """VEP region string. An insertion has end = start - 1."""
    pos, ref, alt = minimal_alleles(int(variant["pos"]), variant["ref"], variant["alt"])
    chrom = "MT" if variant["chrom"] == "M" else variant["chrom"]
    return f"{chrom} {pos} {pos + len(ref) - 1} {ref or '-'}/{alt or '-'} 1"


def _entry_key(text: str) -> tuple[str, ...]:
    """Key of a VEP result: from a region string, or from the VCF line `vep --json` echoes."""
    parts = text.split()
    if len(parts) >= 5 and "/" not in parts[3]:
        parts = vep_region({"chrom": parts[0].removeprefix("chr"), "pos": parts[1], "ref": parts[3], "alt": parts[4]}).split()
    return (parts[0].removeprefix("chr"), *parts[1:4])


def load_vep_json(path: Path, assembly: str) -> list[dict]:
    """Read a saved VEP result: a REST response, or `vep --json` lines."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        entries = json.loads(text)
        entries = entries if isinstance(entries, list) else [entries]
    except json.JSONDecodeError:
        try:
            entries = [json.loads(line) for line in text.splitlines() if line.strip()]
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path} is neither a VEP JSON array nor JSON lines: {exc}") from None
    if not entries or not all(isinstance(e, dict) and e.get("input") for e in entries):
        raise ValueError(f"{path} is not a VEP result: every entry needs an 'input' field")
    builds = {e["assembly_name"] for e in entries if e.get("assembly_name")}
    if builds - {assembly}:
        raise ValueError(f"{path} was annotated on {', '.join(sorted(builds))}, but --assembly is {assembly}")
    return entries


def query_vep(regions: list[str], assembly: str) -> tuple[list[dict], dict[str, str]]:
    """POST region strings to Ensembl. Returns (entries, {region: error})."""
    request = urllib.request.Request(
        VEP_HOSTS[assembly] + VEP_PATH,
        data=json.dumps({"variants": regions}).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as resp:
            data = json.loads(resp.read().decode())
        time.sleep(0.1)  # Ensembl rate limit
        return data, {}
    except urllib.error.HTTPError as exc:
        if exc.code == 400 and len(regions) > 1:
            # One malformed variant makes VEP refuse the whole request: halve until it is alone.
            middle = len(regions) // 2
            left, left_errors = query_vep(regions[:middle], assembly)
            right, right_errors = query_vep(regions[middle:], assembly)
            return left + right, {**left_errors, **right_errors}
        return [], {r: f"Ensembl VEP answered HTTP {exc.code}" for r in regions}
    except (OSError, ValueError) as exc:
        return [], {r: f"Ensembl VEP could not be reached or read: {exc}" for r in regions}


def _clinvar_for_allele(entry: dict, allele: str) -> str:
    """ClinVar terms for exactly this allele. Site-wide `clin_sig` mixes alleles, so it is not used."""
    terms: list[str] = []
    for known in entry.get("colocated_variants", []):
        by_allele = known.get("clin_sig_allele")
        for item in by_allele.split(";") if isinstance(by_allele, str) else []:
            name, _, term = item.partition(":")
            if term and (name.strip().upper() or "-") == allele:  # a deleted allele is "" or "-"
                terms += [t.strip().replace("_", " ") for t in term.split("&")]
    text = "; ".join(dict.fromkeys(terms))
    return text[:1].upper() + text[1:] if text else NOT_IN_CLINVAR


def _frequencies(entry: dict, allele: str) -> dict[str, float]:
    """The higher of the exome and genome frequency of this allele: overall, AFR and NFE."""
    found: dict[str, float] = {}
    for known in entry.get("colocated_variants", []):
        for key, values in (known.get("frequencies") or {}).items():
            if key.upper() != allele or not isinstance(values, dict):
                continue
            for suffix, field in (("", "gnomad_af"), ("_afr", "gnomad_af_afr"), ("_nfe", "gnomad_af_eur")):
                numbers = [values[s + suffix] for s in ("gnomade", "gnomadg")
                           if isinstance(values.get(s + suffix), (int, float))]
                if numbers:
                    found[field] = max([*numbers, found.get(field, 0.0)])
    return found


def annotation_from_vep(variant: dict, entry: dict) -> dict:
    """Read one VEP entry for one variant: MANE Select transcript, else canonical, else the worst."""
    _, _, alt = minimal_alleles(int(variant["pos"]), variant["ref"], variant["alt"])
    allele = alt or "-"
    transcripts = [t for t in entry.get("transcript_consequences", []) if t.get("consequence_terms")]
    worst = entry.get("most_severe_consequence", "unknown")
    for preferred in ([t for t in transcripts if t.get("mane_select")], [t for t in transcripts if t.get("canonical")]):
        if preferred:
            transcripts = preferred
            break
    transcript = min(transcripts, default={},
                     key=lambda t: (worst not in t["consequence_terms"], IMPACT_RANK.get(t.get("impact"), 5)))
    terms = transcript.get("consequence_terms", [worst])
    name = " ".join(filter(None, [transcript.get("hgvsc", ""),
                                  f"({transcript['hgvsp'].split(':')[-1]})" if transcript.get("hgvsp") else ""]))
    return {
        "gene": transcript.get("gene_symbol") or transcript.get("gene_id") or "None",
        "consequence": worst if worst in terms else terms[0],
        "impact": transcript.get("impact", "MODIFIER"),
        "worst_consequence_any_transcript": worst,
        "hgvs": name or vep_region(variant),
        "sift": transcript.get("sift_prediction", "N/A"),
        "polyphen": transcript.get("polyphen_prediction", "N/A"),
        "clinvar_significance": _clinvar_for_allele(entry, allele),
        "gnomad_af": None, "gnomad_af_afr": None, "gnomad_af_eur": None,
        **_frequencies(entry, allele),
        "status": "ok",
    }


def _unannotated(reason: str) -> dict:
    return {
        "gene": "Unknown", "consequence": "unknown", "impact": "UNKNOWN", "hgvs": "N/A", "sift": "N/A",
        "polyphen": "N/A", "clinvar_significance": NOT_ANNOTATED,
        "gnomad_af": None, "gnomad_af_afr": None, "gnomad_af_eur": None, "status": reason,
    }


# ── Full annotation pipeline ───────────────────────────────────────────────────

def is_pathogenic(variant: dict) -> bool:
    """Pathogenic or likely pathogenic in ClinVar, with no benign or conflicting entry for the allele."""
    terms = {t.strip().lower() for t in re.split(r"[;/,]", variant.get("clinvar_significance", ""))}
    return bool(terms & {"pathogenic", "likely pathogenic"}) and not any(
        t in ("benign", "likely benign") or "conflicting" in t for t in terms)


def is_carried(variant: dict) -> bool:
    """False only when the genotype says so. Without genotypes a variant counts as carried."""
    return variant.get("zygosity", "") not in ("not_carried", "no_call")


def rank(variants: list[dict]) -> list[dict]:
    """Carried first, then impact, then ClinVar pathogenic, then rarer."""
    return sorted(variants, key=lambda v: (
        not is_carried(v), IMPACT_RANK.get(v.get("impact", "UNKNOWN"), 5), not is_pathogenic(v), v.get("gnomad_af") or 0.0))


def annotate_variants(variants: list[dict], assembly: str = "GRCh38", saved: list[dict] | None = None) -> list[dict]:
    """Annotate every variant, from a saved VEP result when given, else from Ensembl."""
    regions = {}
    for i, v in enumerate(variants):
        if re.fullmatch(r"[ACGTN]+", v["ref"].upper()) and re.fullmatch(r"[ACGTN]+", v["alt"].upper()):
            regions[i] = vep_region(v)
    entries, errors = list(saved or []), {}
    if saved is None:
        unique = list(dict.fromkeys(regions.values()))
        for start in range(0, len(unique), BATCH_SIZE):
            print(f"  Annotating {min(start + BATCH_SIZE, len(unique))}/{len(unique)} variants")
            found, failed = query_vep(unique[start:start + BATCH_SIZE], assembly)
            entries += found
            errors.update(failed)
    # VEP can leave variants out, so match by input and never by position in the list.
    by_key = {_entry_key(str(e["input"])): e for e in entries if e.get("input")}

    annotated = []
    for i, v in enumerate(variants):
        if i not in regions:
            extra = _unannotated("symbolic, breakend or spanning-deletion allele; not annotated by this skill")
        elif regions[i] in errors:
            extra = _unannotated(errors[regions[i]])
        elif _entry_key(regions[i]) in by_key:
            extra = annotation_from_vep(v, by_key[_entry_key(regions[i])])
        else:
            extra = _unannotated("the VEP result has no entry for this variant")
        annotated.append({**v, **extra})
    return rank(annotated)


# ── Report generation ──────────────────────────────────────────────────────────

def _af(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.3g}"


def _label(v: dict) -> str:
    return f"{v['chrom']}:{v['pos']} {v['ref']}>{v['alt']}"


def summarise(variants: list[dict]) -> dict:
    carried = [v for v in variants if is_carried(v) and v.get("status", "ok") == "ok"]
    return {
        "total_variants": len(variants),
        "annotated": sum(v.get("status", "ok") == "ok" for v in variants),
        "not_annotated": sum(v.get("status", "ok") != "ok" for v in variants),
        "not_carried_or_no_call": sum(not is_carried(v) for v in variants),
        "high_impact": sum(v.get("impact") == "HIGH" for v in carried),
        "moderate_impact": sum(v.get("impact") == "MODERATE" for v in carried),
        "low_impact": sum(v.get("impact") == "LOW" for v in carried),
        "clinvar_pathogenic": sum(is_pathogenic(v) for v in carried),
        "clinvar_conflicting": sum("conflicting" in v.get("clinvar_significance", "").lower() for v in carried),
    }


def generate_report(
    variants: list[dict],
    output_dir: Path,
    input_label: str = "input.vcf",
    *,
    assembly: str = "GRCh38",
    source: str = "demo data",
    notes: list[str] | None = None,
    repro_args: list | None = None,
    input_path: Path | None = None,
) -> None:
    """Write markdown report, JSON, CSV, and reproducibility bundle."""
    output_dir = Path(output_dir)
    (output_dir / "tables").mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    s = summarise(variants)
    total, path_count = s["total_variants"], s["clinvar_pathogenic"]
    missing = [v for v in variants if v.get("status", "ok") != "ok"]
    absent = [v for v in variants if not is_carried(v)]

    first = list(notes or [])
    if missing:
        first.insert(0, f"**Incomplete: {len(missing)} of {total} variants have no annotation.** They may include "
                        "important ones. The reasons are under Not Annotated.")
    if absent:
        first.append(f"{len(absent)} allele(s) are not carried by the first sample, or were not called. "
                     "They are listed last and not counted.")
    failed = [v for v in variants if v.get("filter")]
    if failed:
        first.append(f"{len(failed)} variant(s) failed the VCF FILTER: {', '.join(_label(v) for v in failed[:10])}.")
    if variants and not any(v.get("zygosity") for v in variants):
        first.append("The file has no genotypes, so every listed variant is treated as carried.")

    # ── report.md ──
    lines = [
        "# 🦖 ClawBio VCF Annotator Report",
        "",
        f"**Input**: {input_label}  ",
        f"**Date**: {now}  ",
        f"**Assembly**: {assembly}  ",
        f"**Annotation source**: {source}  ",
        f"**Total variants**: {total} ({s['annotated']} annotated)  ",
        f"**HIGH impact**: {s['high_impact']} | **MODERATE**: {s['moderate_impact']} | **LOW**: {s['low_impact']}<br>",
        f"**ClinVar Pathogenic/Likely Pathogenic**: {path_count} | **Conflicting**: {s['clinvar_conflicting']}",
        "",
    ]
    if first:
        lines += ["## Read This First", "", *(f"- {n}" for n in first), ""]
    lines += [
        "## Variant Table",
        "",
        "Sorted by predicted impact, then ClinVar, then frequency.",
        "",
        "| # | Gene | Variant | Genotype | Consequence | Impact | ClinVar | gnomAD AF |",
        "|---|------|---------|----------|-------------|--------|---------|-----------|",
    ]
    for i, v in enumerate(variants, 1):
        lines.append(
            f"| {i} | {v.get('gene', '?')} | {_label(v)} | {v.get('zygosity') or 'not given'} | "
            f"{v.get('consequence', '?')} | **{v.get('impact', '?')}** | "
            f"{v.get('clinvar_significance', NOT_ANNOTATED)} | {_af(v.get('gnomad_af'))} |"
        )

    if missing:
        lines += ["", "## Not Annotated", "", "| Variant | Why |", "|---|---|"]
        lines += [f"| {_label(v)} | {v['status']} |" for v in missing]

    lines += ["", "## Detailed Annotations", ""]
    for i, v in enumerate(variants, 1):
        if v.get("status", "ok") != "ok":
            continue
        rows = [
            ("rsID", v.get("id") or "N/A"), ("HGVS", v.get("hgvs", "N/A")), ("Genotype", v.get("zygosity") or "not given"),
            ("Consequence", v.get("consequence", "N/A")), ("Impact", v.get("impact", "N/A")),
            ("SIFT", v.get("sift", "N/A")), ("PolyPhen", v.get("polyphen", "N/A")),
            ("ClinVar", v.get("clinvar_significance", NOT_ANNOTATED)),
            ("gnomAD AF (global)", _af(v.get("gnomad_af"))), ("gnomAD AF (AFR)", _af(v.get("gnomad_af_afr"))),
            ("gnomAD AF (NFE)", _af(v.get("gnomad_af_eur"))),
        ]
        worst = v.get("worst_consequence_any_transcript")
        if worst and worst != v.get("consequence"):
            rows.append(("Worst on another transcript", worst))
        lines += [f"### {i}. {v.get('gene', 'Unknown')} — {_label(v)}", "", "| Field | Value |", "|-------|-------|"]
        lines += [f"| **{k}** | {value} |" for k, value in rows] + [""]

    lines += [
        "## What These Fields Mean",
        "",
        "- ClinVar terms are for this exact allele, without review stars. One old submission reads the same as an expert panel.",
        "- Impact is VEP's class of consequence, not harm. A HIGH variant can be benign and a MODERATE one disease-causing.",
        "- gnomAD AF is the higher of the exome and genome frequencies. N/A means no record, not zero.",
        "- A variant that is not in the file was not looked at.",
        DISCLAIMER,
    ]
    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")

    # ── results.json (the variant list) and result.json (the ClawBio envelope) ──
    (output_dir / "results.json").write_text(json.dumps(variants, indent=2), encoding="utf-8")
    write_result_json(
        output_dir, "vcf-annotator", VERSION, summary={**s, "assembly": assembly, "annotation_source": source},
        data={"variants_file": "results.json", "notes": first},
        input_checksum=sha256_file(input_path) if input_path else "",
    )

    # ── tables/variants.csv ──
    csv_fields = [
        "chrom", "pos", "id", "ref", "alt", "zygosity", "filter", "gene", "consequence", "impact",
        "hgvs", "sift", "polyphen", "clinvar_significance",
        "gnomad_af", "gnomad_af_afr", "gnomad_af_eur", "status",
    ]
    with open(output_dir / "tables" / "variants.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(variants)

    # ── reproducibility bundle ──
    out = output_dir.resolve()
    write_portable_commands_sh(
        out,
        ReproCommand(
            script_path=Path(__file__).resolve().relative_to(_PROJECT_ROOT),
            args=[*(repro_args or ["--demo"]), "--output", ReproPath(out, anchor="output_dir")],
            comment="Reproduce this vcf-annotator run",
        ),
        repo_root=_PROJECT_ROOT,
    )
    write_environment_yml(out, "clawbio-vcf-annotator", [])
    write_checksums(
        [out / n for n in ("report.md", "results.json", "result.json", "tables/variants.csv",
                           "reproducibility/environment.yml")], out, anchor=out)

    print(f"\n✅ Report: {output_dir}/report.md")
    print(f"📊 {total} variants, {s['annotated']} annotated | HIGH: {s['high_impact']} | Pathogenic: {path_count}")
    print(f"🔒 Checksums: {output_dir}/reproducibility/checksums.sha256")


# ── Main ───────────────────────────────────────────────────────────────────────

def _fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="ClawBio VCF Annotator — variant annotation with Ensembl VEP, including ClinVar and gnomAD"
    )
    parser.add_argument("--input",  type=str, help="Input VCF file path")
    parser.add_argument("--output", type=str, default="vcf_report", help="Output directory")
    parser.add_argument("--demo",   action="store_true", help="Run with built-in demo data")
    parser.add_argument("--assembly", default="GRCh38", choices=sorted(VEP_HOSTS), help="Genome build of the VCF")
    parser.add_argument("--vep-json", type=str, help="Saved VEP result to use instead of the network")
    args = parser.parse_args()

    if not args.demo and not args.input:
        parser.error("Provide --input or use --demo")

    output_dir = Path(args.output)

    if args.demo:
        print("🦖 ClawBio VCF Annotator — DEMO MODE")
        print("   Using built-in demo variants (no network calls)")
        generate_report(DEMO_ANNOTATIONS, output_dir, "demo_variants.vcf",
                        source="built-in demo data, read from ClinVar, gnomAD and VEP on 2026-12-23")
        return

    print("🦖 ClawBio VCF Annotator")
    vcf_path = Path(args.input)
    if not vcf_path.exists():
        _fail(f"File not found: {vcf_path}")
    print(f"   Input : {vcf_path}")
    print(f"   Output: {output_dir}\n")
    print("📂 Parsing VCF …")
    notes: list[str] = []
    try:
        raw_variants = parse_vcf(vcf_path)
        if not raw_variants:
            _fail("no variant records in input")
        build, calls = read_context(vcf_path)
        if build and build != args.assembly:
            _fail(f"{vcf_path.name} says it is {build}, but --assembly is {args.assembly}. The same position is a "
                  f"different place in the other build. Re-run with --assembly {build}.")
        if not build:
            notes.append(f"The VCF header does not name its genome build. {args.assembly} was assumed; "
                         "if that is wrong, every result here is wrong.")
        saved = load_vep_json(Path(args.vep_json), args.assembly) if args.vep_json else None
    except (OSError, UnicodeError) as exc:
        _fail(f"could not read VCF: {exc}")
    except ValueError as exc:
        _fail(str(exc))
    print(f"   Found {len(raw_variants)} variants")

    print("🔬 Annotating …")
    variants = annotate_variants(raw_variants) if saved is None and args.assembly == "GRCh38" else \
        annotate_variants(raw_variants, args.assembly, saved)
    if not any(v.get("status", "ok") == "ok" for v in variants):
        _fail(f"no variant could be annotated, so no report was written. First reason: {variants[0]['status']}")
    for v in variants:
        extra = calls.get((v["chrom"], v["pos"], v["ref"], v["alt"]), {})
        v.update({key: value for key, value in extra.items() if value})
    variants = rank(variants)

    print("\n📝 Generating report …")
    repro_args: list = ["--input", ReproPath(vcf_path.resolve()), "--assembly", args.assembly]
    if args.vep_json:
        repro_args += ["--vep-json", ReproPath(Path(args.vep_json).resolve())]
    generate_report(
        variants, output_dir, vcf_path.name, assembly=args.assembly, notes=notes, repro_args=repro_args, input_path=vcf_path,
        source="saved VEP result" if args.vep_json else f"Ensembl VEP ({VEP_HOSTS[args.assembly].removeprefix('https://')})",
    )


if __name__ == "__main__":
    main()
