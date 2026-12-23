#!/usr/bin/env python3
"""Clinical Variant Reporter — ACMG/AMP 2015 variant classification from VCF.

Applies the 10 of 28 ACMG/AMP criteria that can be automated from VEP output, combines
them by the 2015 rules, and writes a research report with per-criterion evidence
audit trails and ACMG SF v3.2 secondary findings screening.

Usage:
    python clinical_variant_reporter.py --demo --output /tmp/acmg_demo
    python clinical_variant_reporter.py --input patient.vcf --output report_dir
    python clinical_variant_reporter.py --input patient.vcf --genes "BRCA1,BRCA2" --output report_dir
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shlex
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]

sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(PROJECT_ROOT))
from clawbio.common.reproducibility import write_checksums, write_commands_sh, write_environment_yml
from acmg_engine import (
    ACMG_SF_V32_GENES,
    ClassifiedVariant,
    VariantEvidence,
    assign_sf_reportability,
    classify_variant,
)
from self_audit import ABSTAIN_LABEL, audit_classified, expected_from_record

DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Consult a healthcare "
    "professional before making any medical decisions."
)

VEP_REST_HOST = "https://rest.ensembl.org"
VEP_REST_HOST_GRCH37 = "https://grch37.rest.ensembl.org"
VEP_REST_PATH = "/vep/homo_sapiens/region"
ENSEMBL_INFO_VARIATION_PATH = "/info/variation/homo_sapiens"
VEP_REST_URL = VEP_REST_HOST + VEP_REST_PATH
VEP_BATCH_SIZE = 200
VEP_RATE_LIMIT_SECONDS = 0.07  # ~15 requests/second
GNOMAD_VERSION_LABEL = "v4.1"  # info/variation does not list gnomAD; no live source exists
DEMO_CLINVAR_LABEL = "MyVariant.info copy, retrieved 2026-12-23"
DEMO_GNOMAD_LABEL = "MyVariant.info copy, retrieved 2026-12-23"
VERSION = "0.2.0"
DEMO_VCF = SCRIPT_DIR / "example_data" / "acmg_demo_panel.vcf"

# Lengths of a few chromosomes in each assembly, to recognise the build from ##contig lines.
CONTIG_LENGTHS = {
    "GRCh37": {"1": 249250621, "2": 243199373, "13": 115169878, "17": 81195210, "X": 155270560},
    "GRCh38": {"1": 248956422, "2": 242193529, "13": 114364328, "17": 83257441, "X": 156040895},
}


def _ensembl_rest_host(assembly: str) -> str:
    """The main Ensembl REST host always serves GRCh38 and silently ignores
    an ``assembly`` query parameter; GRCh37 data (and its ClinVar/dbSNP/OMIM
    versions, which the two hosts do not agree on) lives only on the separate
    grch37.rest.ensembl.org mirror. Both the VEP annotation POST and the
    data-source version GET must route through this, so a GRCh37 run never
    certifies data, or a version, that actually came from the GRCh38 host."""
    return VEP_REST_HOST_GRCH37 if assembly == "GRCh37" else VEP_REST_HOST


# ---------------------------------------------------------------------------
# VCF parsing (lightweight, no pysam dependency)
# ---------------------------------------------------------------------------
@dataclass
class VcfRecord:
    chrom: str
    pos: int
    id: str
    ref: str
    alt: str
    qual: str
    filt: str
    info: dict[str, str]
    genotype: str | None = None
    sample: dict[str, str] | None = None  # FORMAT key -> value for the first sample (GT, AD, DP, ...)
    alt_index: int = 1  # 1-based index of this ALT among the record's ALT alleles


@dataclass
class VcfMeta:
    """What the file says about itself, and which of its alleles were not evaluated."""
    assembly: str | None = None
    samples: list[str] = field(default_factory=list)
    skipped: list[dict[str, str]] = field(default_factory=list)


def _assembly_from_header(line: str) -> str | None:
    """GRCh37, GRCh38 or None from one ``##reference`` or ``##contig`` line."""
    lowered = line.lower()
    if lowered.startswith("##reference") or "assembly=" in lowered:
        if re.search(r"grch38|hg38|hs38|b38", lowered):
            return "GRCh38"
        if re.search(r"grch37|hg19|hs37|b37", lowered):
            return "GRCh37"
    contig = re.search(r"^##contig=<.*?ID=(?:chr)?([^,>]+).*?length=(\d+)", line)
    if contig:
        for assembly, lengths in CONTIG_LENGTHS.items():
            if lengths.get(contig.group(1)) == int(contig.group(2)):
                return assembly
    return None


def _open_vcf_lines(path: Path):
    """Yield text lines from a VCF, a gzipped VCF or a BCF (which needs pysam)."""
    with open(path, "rb") as fh:
        magic = fh.read(2)
    if magic == b"\x1f\x8b":
        import gzip
        with gzip.open(path, "rb") as fh:
            is_bcf = fh.read(3) == b"BCF"
        if not is_bcf:
            with gzip.open(path, "rt") as fh:
                yield from fh
            return
    else:
        with open(path, "rb") as fh:
            is_bcf = fh.read(3) == b"BCF"
    if is_bcf:
        try:
            import pysam
        except ImportError:
            raise ValueError(
                "reading BCF needs pysam; install it, or convert with `bcftools view -Ov`") from None
        with pysam.VariantFile(str(path)) as bcf:
            yield from str(bcf.header).splitlines(keepends=True)
            for rec in bcf:
                yield str(rec)
        return
    with open(path, "rt", encoding="utf-8") as fh:
        yield from fh


def read_vcf(path: Path) -> tuple[list[VcfRecord], VcfMeta]:
    """Parse a VCF/BCF into one record per ALT allele, plus what the header says.

    Raises ValueError on anything that is not VCF, so a wrong file can never come back as
    a clean report with zero variants. Symbolic, spanning-deletion and missing ALT alleles
    cannot be classified here; they are listed in ``meta.skipped`` rather than dropped.
    """
    records: list[VcfRecord] = []
    meta = VcfMeta()
    saw_columns = False

    for number, line in enumerate(_open_vcf_lines(path), start=1):
        line = line.rstrip("\r\n")
        if not line.strip():
            continue
        if line.startswith("##"):
            found = _assembly_from_header(line)
            if found and meta.assembly and found != meta.assembly:
                raise ValueError(f"line {number}: header names both {meta.assembly} and {found}")
            meta.assembly = meta.assembly or found
            continue
        if line.startswith("#CHROM"):
            saw_columns = True
            meta.samples = line.split("\t")[9:]
            continue
        if line.startswith("#"):
            continue
        fields = line.split("\t")
        if not saw_columns:
            raise ValueError(f"not a VCF: no #CHROM column header before line {number}")
        if len(fields) < 8:
            raise ValueError(f"line {number}: expected at least 8 tab-separated columns, found {len(fields)}")
        if not fields[1].isdigit():
            raise ValueError(f"line {number}: POS is not a number: {fields[1]!r}")

        info: dict[str, str] = {}
        for item in fields[7].split(";"):
            if "=" in item:
                k, v = item.split("=", 1)
                info[k] = v
            else:
                info[item] = "true"

        genotype = None
        sample = None
        if len(fields) >= 10:
            sample = dict(zip(fields[8].split(":"), fields[9].split(":")))
            genotype = sample.get("GT")

        for alt_idx, alt_allele in enumerate(fields[4].split(","), start=1):
            alt_allele = alt_allele.strip()
            if not re.fullmatch(r"[ACGTNacgtn]+", alt_allele) or not re.fullmatch(r"[ACGTNacgtn]+", fields[3]):
                if alt_allele not in (".", "<NON_REF>", "<*>"):
                    meta.skipped.append({
                        "variant": f"{fields[0]}:{fields[1]}:{fields[3]}:{alt_allele}",
                        "reason": "symbolic, breakend or spanning-deletion allele; not classified by this skill",
                    })
                continue
            records.append(VcfRecord(
                chrom=fields[0],
                pos=int(fields[1]),
                id=fields[2],
                ref=fields[3].upper(),
                alt=alt_allele.upper(),
                qual=fields[5],
                filt=fields[6],
                info=info,
                genotype=genotype,
                sample=sample,
                alt_index=alt_idx,
            ))

    if not saw_columns:
        raise ValueError("not a VCF: no #CHROM column header")
    return records, meta


def parse_vcf(path: Path) -> list[VcfRecord]:
    """Parse a VCF file into a list of VcfRecord objects (one per ALT allele)."""
    return read_vcf(path)[0]


def zygosity(record: VcfRecord | None) -> str:
    """het, hom, hemi, not_carried or no_call for THIS alt allele; "" for a sites-only VCF."""
    gt = (record.genotype if record else None) or ""
    if not gt:
        return ""
    alleles = gt.replace("|", "/").split("/")
    if any(not a.isdigit() for a in alleles):
        return "no_call"
    copies = alleles.count(str(record.alt_index))
    if copies == 0:
        return "not_carried"
    if len(alleles) == 1:
        return "hemi"
    return "hom" if copies == len(alleles) else "het"


# ---------------------------------------------------------------------------
# Evidence collection — demo mode (pre-cached, offline)
# ---------------------------------------------------------------------------
def load_demo_evidence_cache() -> dict[str, dict]:
    """Load pre-cached evidence for demo variants."""
    cache_path = SCRIPT_DIR / "example_data" / "demo_evidence_cache.json"
    with open(cache_path) as fh:
        return json.load(fh)


def build_evidence_from_cache(record: VcfRecord, cache: dict[str, dict]) -> VariantEvidence:
    """Build VariantEvidence from the pre-cached demo evidence."""
    key = f"{record.chrom}:{record.pos}:{record.ref}:{record.alt}"
    cached = cache.get(key, {})

    return VariantEvidence(
        chrom=record.chrom,
        pos=record.pos,
        ref=record.ref,
        alt=record.alt,
        rsid=record.id if record.id != "." else "",
        gene=cached.get("gene", record.info.get("GENE", "")),
        consequence=cached.get("consequence", ""),
        impact=cached.get("impact", ""),
        hgvsc=cached.get("hgvsc", ""),
        hgvsp=cached.get("hgvsp", ""),
        transcript=cached.get("transcript", ""),
        clinvar_significance=cached.get("clinvar_significance", ""),
        clinvar_review_stars=cached.get("clinvar_review_stars", 0),
        gnomad_af=cached.get("gnomad_af"),
        gnomad_af_popmax=cached.get("gnomad_af_popmax"),
        cadd_phred=cached.get("cadd_phred"),
        sift_prediction=cached.get("sift_prediction", ""),
        polyphen_prediction=cached.get("polyphen_prediction", ""),
        spliceai_max_delta=cached.get("spliceai_max_delta"),
        is_lof=cached.get("is_lof", False),
        is_missense=cached.get("is_missense", False),
        is_synonymous=cached.get("is_synonymous", False),
        is_inframe_indel=cached.get("is_inframe_indel", False),
        exon=cached.get("exon", ""),
        gnomad_queried=bool(cached) and cached.get("gnomad_queried", True),
        annotated=bool(cached),
        known_rsids=tuple(cached.get("known_rsids", ())),
    )


# ---------------------------------------------------------------------------
# Evidence collection — live mode (VEP REST API)
# ---------------------------------------------------------------------------
def _minimal_alleles(record: VcfRecord) -> tuple[int, str, str]:
    """(position, ref, alt) after dropping shared trailing then leading bases.

    A multi-allelic site shares one REF, so ALTs carry padding: REF=CTT ALT=CT is a
    one-base deletion. Either allele can come back empty; the position is then the first
    deleted base, or the base after the insertion point.
    """
    pos, ref, alt = record.pos, record.ref, record.alt
    while len(ref) > 1 and len(alt) > 1 and ref[-1] == alt[-1]:
        ref, alt = ref[:-1], alt[:-1]
    while ref and alt and ref[0] == alt[0]:
        pos, ref, alt = pos + 1, ref[1:], alt[1:]
    return pos, ref, alt


def _vcf_to_vep_region(record: VcfRecord) -> str:
    """Convert a VCF record to VEP region format: 'chr start end alleles strand'."""
    chrom = record.chrom.removeprefix("chr")
    chrom = "MT" if chrom == "M" else chrom
    pos, ref, alt = _minimal_alleles(record)
    # An insertion has end = start - 1 in Ensembl coordinates.
    return f"{chrom} {pos} {pos + len(ref) - 1} {ref or '-'}/{alt or '-'} 1"


def _clinvar_significance_for_alt(clin_sig_allele: object, alt: str) -> str:
    """Return the VEP ClinVar terms asserted for exactly ``alt``.

    ``colocated_variants[].clin_sig`` is a site-level aggregate, so it can
    combine assertions for different alternate alleles.  VEP's allele-specific
    string is a semicolon-delimited sequence of ``ALT:terms`` entries.  Its
    undocumented non-string shapes cannot establish an ALT-to-assertion link,
    and malformed entries are deliberately treated as absent evidence.
    """
    if not isinstance(clin_sig_allele, str) or not clin_sig_allele.strip():
        return ""

    queried_alt = alt.upper()
    matching_terms: list[str] = []
    for entry in clin_sig_allele.split(";"):
        entry = entry.strip()
        if entry.count(":") != 1:
            return ""
        allele, terms = (part.strip() for part in entry.split(":", 1))
        if not terms:
            return ""
        # VEP writes a deleted allele as "" or "-" here (seen for rs80359550: ":pathogenic").
        if (allele.upper() or "-") == queried_alt:
            matching_terms.append(terms)

    # ``&`` is the allele-specific VEP term separator.  The ACMG engine
    # normalises it alongside ClinVar's other multi-value separators.
    return "&".join(matching_terms)


# Most to least severe, for choosing a term within one transcript (Ensembl VEP order).
_SEVERITY = [
    "transcript_ablation", "splice_acceptor_variant", "splice_donor_variant", "stop_gained",
    "frameshift_variant", "stop_lost", "start_lost", "inframe_insertion", "inframe_deletion",
    "missense_variant", "protein_altering_variant", "splice_donor_5th_base_variant",
    "splice_region_variant", "splice_donor_region_variant", "splice_polypyrimidine_tract_variant",
    "synonymous_variant",
]


def _severity(term: str) -> int:
    return _SEVERITY.index(term) if term in _SEVERITY else len(_SEVERITY)


def _choose_transcript(vep_result: dict) -> tuple[dict, str]:
    """The transcript to classify on, and its most severe consequence term.

    MANE Select first, then Ensembl canonical, then whichever transcript carries VEP's
    most severe term. Taking the worst effect across every transcript would call PVS1 on a
    minor isoform (Abou Tayoun et al. 2018 require a biologically relevant transcript).
    """
    most_severe = vep_result.get("most_severe_consequence", "")
    transcripts = [t for t in vep_result.get("transcript_consequences", []) if t.get("consequence_terms")]
    for is_preferred in (lambda t: t.get("mane_select") or "MANE_Select" in (t.get("mane") or []),
                         lambda t: t.get("canonical")):
        preferred = [t for t in transcripts if is_preferred(t)]
        if preferred:
            transcripts = preferred
            break
    if not transcripts:
        return {}, most_severe
    best = min(transcripts, key=lambda t: (most_severe not in t["consequence_terms"],
                                           min(map(_severity, t["consequence_terms"]))))
    if most_severe in best["consequence_terms"]:
        return best, most_severe
    return best, min(best["consequence_terms"], key=_severity)


def _allele_frequencies(vep_result: dict, allele: str) -> tuple[float | None, float | None]:
    """(global, highest single-population) gnomAD frequency of exactly this allele.

    Exomes and genomes are both read and the higher is used: a non-coding variant often has
    genome data only. Populations with no reported allele are zeros and never win.
    """
    overall: list[float] = []
    populations: list[float] = []
    for cv in vep_result.get("colocated_variants", []):
        for key, freqs in (cv.get("frequencies") or {}).items():
            if key.upper() != allele or not isinstance(freqs, dict):
                continue
            for label, value in freqs.items():
                if not isinstance(value, (int, float)):
                    continue
                if label in ("gnomade", "gnomadg", "gnomad"):
                    overall.append(value)
                # "ami" is a few hundred Amish samples and "remaining" is a mixture.
                elif label.startswith("gnomad") and not label.endswith(("_ami", "_remaining", "_oth")):
                    populations.append(value)
    return (max(overall) if overall else None), (max(populations) if populations else None)


def _known_rsids(vep_result: dict, allele: str) -> tuple[str, ...]:
    """dbSNP IDs VEP lists at this position whose alleles include this one."""
    found = []
    for cv in vep_result.get("colocated_variants", []):
        rsid = str(cv.get("id", ""))
        alleles = str(cv.get("allele_string", "")).upper().split("/")
        if rsid.startswith("rs") and (alleles == [""] or allele in alleles[1:] or len(allele) > 1 or allele == "-"):
            found.append(rsid)
    return tuple(found)


def _max_splice_delta(transcript: dict) -> float | None:
    scores = transcript.get("spliceai")
    if not isinstance(scores, dict):
        return None
    deltas = [float(v) for k, v in scores.items()
              if k.upper().startswith("DS_") and k.upper() != "DS_MAX" and v not in (None, "")]
    return max(deltas) if deltas else None


def _extract_evidence_from_vep(vep_result: dict, record: VcfRecord) -> VariantEvidence:
    """Extract VariantEvidence fields from a single VEP REST response entry."""
    _, _, minimal_alt = _minimal_alleles(record)
    allele = minimal_alt or "-"
    transcript, consequence = _choose_transcript(vep_result)

    clinvar_sig = ""
    for cv in vep_result.get("colocated_variants", []):
        # Never fall back to ``clin_sig``: it aggregates all ClinVar
        # assertions at this coordinate, including other ALT alleles.
        # The REST response does not provide an independently verifiable
        # allele-specific review-star field, so live ClinVar rules remain
        # withheld unless a future API supplies one with the assertion.
        clinvar_sig = clinvar_sig or _clinvar_significance_for_alt(cv.get("clin_sig_allele"), allele)

    gnomad_af, gnomad_af_popmax = _allele_frequencies(vep_result, allele)
    rsids = _known_rsids(vep_result, allele)

    from acmg_engine import (
        INFRAME_CONSEQUENCES,
        LOF_CONSEQUENCES,
        MISSENSE_CONSEQUENCES,
        SYNONYMOUS_CONSEQUENCES,
    )

    return VariantEvidence(
        chrom=record.chrom,
        pos=record.pos,
        ref=record.ref,
        alt=record.alt,
        rsid=record.id if record.id != "." else (rsids[0] if rsids else ""),
        gene=transcript.get("gene_symbol") or record.info.get("GENE", ""),
        consequence=consequence,
        impact=transcript.get("impact", ""),
        hgvsc=transcript.get("hgvsc", ""),
        hgvsp=transcript.get("hgvsp", ""),
        transcript=transcript.get("transcript_id", ""),
        clinvar_significance=clinvar_sig,
        clinvar_review_stars=0,
        clinvar_stars_known=False,
        gnomad_af=gnomad_af,
        gnomad_af_popmax=gnomad_af_popmax,
        cadd_phred=transcript.get("cadd_phred"),
        sift_prediction=transcript.get("sift_prediction", ""),
        polyphen_prediction=transcript.get("polyphen_prediction", ""),
        spliceai_max_delta=_max_splice_delta(transcript),
        is_lof=consequence in LOF_CONSEQUENCES,
        is_missense=consequence in MISSENSE_CONSEQUENCES,
        is_synonymous=consequence in SYNONYMOUS_CONSEQUENCES,
        is_inframe_indel=consequence in INFRAME_CONSEQUENCES,
        exon=transcript.get("exon", ""),
        known_rsids=rsids,
    )


def _unannotated(record: VcfRecord) -> VariantEvidence:
    """Evidence for a variant the annotation source did not answer for: nothing is assumed."""
    return VariantEvidence(
        chrom=record.chrom, pos=record.pos, ref=record.ref, alt=record.alt,
        rsid=record.id if record.id != "." else "",
        gene=record.info.get("GENE", ""), gnomad_queried=False, annotated=False,
    )


def _vep_input_key(text: str) -> tuple[str, ...]:
    """Key for matching a VEP result to a record: its region string, or CHROM/POS/REF/ALT."""
    parts = text.split()
    if len(parts) >= 5 and "/" not in parts[3]:   # a VCF line, as `vep --json` echoes it
        return (parts[0].removeprefix("chr"), parts[1], parts[3].upper(), parts[4].upper())
    return tuple(parts)


def annotate_variants_from_file(
    records: list[VcfRecord], path: Path, assembly: str = "GRCh38",
) -> tuple[list[VariantEvidence], dict[str, str] | None]:
    """Use a saved VEP result instead of the network: a REST response, or `vep --json` output."""
    text = path.read_text(encoding="utf-8")
    try:
        results = json.loads(text)
        results = results if isinstance(results, list) else [results]
    except json.JSONDecodeError:
        try:
            results = [json.loads(line) for line in text.splitlines() if line.strip()]
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path} is neither a VEP JSON array nor JSON lines: {exc}") from None
    if not results or not all(isinstance(r, dict) and r.get("input") for r in results):
        raise ValueError(f"{path} is not a VEP result: every entry needs an 'input' field")
    builds = {r["assembly_name"] for r in results if r.get("assembly_name")}
    if builds - {assembly}:
        raise ValueError(f"{path} was annotated on {', '.join(sorted(builds))}, but --assembly is {assembly}")

    by_key = {_vep_input_key(str(r["input"])): r for r in results}
    evidence = []
    for rec in records:
        hit = (by_key.get(_vep_input_key(_vcf_to_vep_region(rec)))
               or by_key.get((rec.chrom.removeprefix("chr"), str(rec.pos), rec.ref, rec.alt)))
        evidence.append(_extract_evidence_from_vep(hit, rec) if hit else _unannotated(rec))
    if not any(ev.annotated for ev in evidence) and evidence:
        raise ValueError(f"no variant in the VCF matches an entry in {path}")
    return evidence, {}


def _fetch_ensembl_data_versions(assembly: str = "GRCh38") -> dict[str, str] | None:
    """Query the live source versions bundled with Ensembl's variation data
    (ClinVar, dbSNP, OMIM), for the Data Sources report section. gnomAD is not
    listed by this endpoint and stays a hardcoded constant (GNOMAD_VERSION_LABEL).

    Uses the same assembly-selected host as the VEP annotation call
    (_ensembl_rest_host) — see that function's docstring for why a GRCh37 run
    must not hit the GRCh38 host here either.
    """
    try:
        import requests
        resp = requests.get(
            _ensembl_rest_host(assembly) + ENSEMBL_INFO_VARIATION_PATH,
            headers={"Accept": "application/json"},  # GET, not a body: Accept, not Content-Type
            timeout=10,
        )
        resp.raise_for_status()
        sources = resp.json()
    except Exception as exc:
        print(f"WARNING: could not fetch Ensembl data source versions ({exc}).", file=sys.stderr)
        return None

    versions: dict[str, str] = {}
    name_to_key = {"ClinVar": "clinvar", "dbSNP": "dbsnp", "OMIM": "omim"}
    for src in sources if isinstance(sources, list) else []:
        key = name_to_key.get(src.get("name", ""))
        if key and src.get("version"):
            versions[key] = src["version"]
    return versions or None


def annotate_variants_vep(
    records: list[VcfRecord],
    assembly: str = "GRCh38",
) -> tuple[list[VariantEvidence], dict[str, str] | None]:
    """Annotate variants via Ensembl VEP REST API.

    Returns (evidence_list, source_versions). A VEP batch failure aborts the
    run rather than returning placeholder evidence that can be misclassified.
    source_versions still distinguishes successful annotation states:
      - None: no annotation was attempted, so a report must not make any
        data-source claim at all.
      - {} (empty dict): annotation succeeded, but the separate Ensembl
        data-source version lookup itself failed. Annotation is real; the
        version check is what's missing.
      - a non-empty dict: the lookup succeeded (individual sources may still
        be absent from Ensembl's response).

    The POST is routed through the assembly-selected host (_ensembl_rest_host)
    so a GRCh37 run does not silently get GRCh38 annotations from the main host.
    """
    try:
        import requests
    except ImportError:
        print("ERROR: 'requests' package required for live mode. Install: pip install requests", file=sys.stderr)
        sys.exit(1)

    evidence_list: list[VariantEvidence] = []
    any_batch_succeeded = False
    vep_url = _ensembl_rest_host(assembly) + VEP_REST_PATH

    for batch_start in range(0, len(records), VEP_BATCH_SIZE):
        batch = records[batch_start:batch_start + VEP_BATCH_SIZE]
        regions = [_vcf_to_vep_region(r) for r in batch]

        try:
            resp = requests.post(
                vep_url,
                json={"variants": regions},
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                params={
                    "assembly": assembly, "transcript_version": 1, "hgvs": 1, "mane": 1,
                    "canonical": 1, "numbers": 1, "CADD": 1, "SpliceAI": 1,
                },
                timeout=60,
            )
            resp.raise_for_status()
            vep_results = resp.json()
        except Exception as exc:
            raise RuntimeError(
                f"VEP annotation failed for a batch of {len(batch)} variants "
                f"(batch starting at index {batch_start})."
            ) from exc

        if not isinstance(vep_results, list) or not all(isinstance(vr, dict) for vr in vep_results):
            raise RuntimeError(
                f"Malformed VEP response for a batch of {len(batch)} variants "
                f"(batch starting at index {batch_start})."
            )

        any_batch_succeeded = True
        result_map: dict[str, dict] = {}
        for vr in vep_results:
            loc = vr.get("input", "")
            result_map[loc] = vr

        for rec, region in zip(batch, regions):
            vep_result = result_map.get(region, {})
            if vep_result:
                evidence_list.append(_extract_evidence_from_vep(vep_result, rec))
            else:
                evidence_list.append(_unannotated(rec))

        time.sleep(VEP_RATE_LIMIT_SECONDS)

    if not any_batch_succeeded:
        source_versions = None
    else:
        fetched = _fetch_ensembl_data_versions(assembly=assembly)
        # Annotation succeeded even if this lookup didn't: {} (not None) marks
        # "tried and failed" so the report can't confuse this with "nothing
        # was annotated" (see _data_source_versions_for_report).
        source_versions = fetched if fetched is not None else {}
    return evidence_list, source_versions


# ---------------------------------------------------------------------------
# Classification pipeline
# ---------------------------------------------------------------------------
def run_classification(
    records: list[VcfRecord],
    demo: bool = False,
    gene_filter: set[str] | None = None,
    assembly: str = "GRCh38",
    vep_json: Path | None = None,
) -> tuple[list[ClassifiedVariant], dict[str, str] | None]:
    """Run the full ACMG classification pipeline on VCF records.

    Returns (classified, source_versions); source_versions is always None in
    demo mode and is the Ensembl data-source versions captured at annotation
    time in live mode (None if annotation never succeeded).
    """
    if demo:
        cache = load_demo_evidence_cache()
        evidence_list = [build_evidence_from_cache(r, cache) for r in records]
        source_versions = None
    elif vep_json:
        evidence_list, source_versions = annotate_variants_from_file(records, vep_json, assembly=assembly)
    else:
        evidence_list, source_versions = annotate_variants_vep(records, assembly=assembly)

    if gene_filter:
        wanted = {g.upper() for g in gene_filter}
        evidence_list = [e for e in evidence_list if e.gene.upper() in wanted]

    # Fail-closed self-audit: hard-abstain any variant that violates a deterministic
    # invariant (wrong-variant identity, contradictory evidence, missing provenance)
    # rather than emit a confident, possibly-wrong classification.
    record_by_key = {f"{r.chrom}:{r.pos}:{r.ref}:{r.alt}": r for r in records}
    classified: list[ClassifiedVariant] = []
    for ev in evidence_list:
        cv = classify_variant(ev)
        rec = record_by_key.get(f"{ev.chrom}:{ev.pos}:{ev.ref}:{ev.alt}")
        audit = audit_classified(cv, expected_from_record(rec), record=rec)
        cv.audit_violations = audit.violations
        if rec is not None:
            cv.genotype, cv.zygosity, cv.filt = rec.genotype or "", zygosity(rec), rec.filt
        if not audit.passed:
            cv.classification = ABSTAIN_LABEL
        classified.append(cv)
    assign_sf_reportability(classified)
    return classified, source_versions


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------
CLASS_ORDER = ["Pathogenic", "Likely Pathogenic", "Uncertain Significance", "Likely Benign", "Benign"]
CLASS_SHORT = {"Pathogenic": "P", "Likely Pathogenic": "LP", "Uncertain Significance": "VUS", "Likely Benign": "LB", "Benign": "B"}


def _data_source_versions_for_report(
    demo: bool, source_versions: dict[str, str] | None, vep_json: Path | None = None,
) -> dict[str, str]:
    """Prose labels for the Markdown Data Sources table. Never performs a
    network call: source_versions must already be captured
    (annotate_variants_vep, at annotation time), and is one of three states
    that each get their own label rather than collapsing into one sentence:

      - None: no VEP batch succeeded this run, so no claim can be made about
        any source, including gnomAD's hardcoded constant.
      - {} (empty dict): at least one VEP batch succeeded, but the separate
        Ensembl data-source version lookup itself failed (network/HTTP/JSON
        error) — annotation is real, only the version check is missing.
      - a non-empty dict: the lookup succeeded; an individual source can
        still be absent from Ensembl's response (e.g. no ClinVar entry),
        reported per-source rather than as a run-wide failure.

    See _structured_data_source_versions for the machine-readable form used
    by result.json / database_versions.json.
    """
    if demo:
        return {
            "ClinVar": f"{DEMO_CLINVAR_LABEL} (demo cache)",
            "gnomAD": f"{DEMO_GNOMAD_LABEL} (demo cache)",
        }

    gnomad_label = f"{GNOMAD_VERSION_LABEL} (hardcoded; Ensembl serves no gnomAD version endpoint)"

    if vep_json:
        note = f"not recorded in the saved VEP result ({vep_json.name})"
        return {"ClinVar": note, "gnomAD": note}

    if source_versions is None:
        note = "unavailable (no variant was successfully annotated this run)"
        return {"ClinVar": note, "gnomAD": note}

    if not source_versions:
        return {
            "ClinVar": "unavailable (annotation succeeded, but the Ensembl version lookup failed)",
            "gnomAD": gnomad_label,
        }

    clinvar_v = source_versions.get("clinvar")
    clinvar_label = (
        f"{clinvar_v} (via Ensembl /info/variation/homo_sapiens)" if clinvar_v
        else "unavailable (Ensembl did not report a ClinVar version this run)"
    )
    return {
        "ClinVar": clinvar_label,
        "gnomAD": gnomad_label,
    }


def _structured_data_source_versions(
    demo: bool, source_versions: dict[str, str] | None, vep_json: Path | None = None,
) -> dict[str, str | None]:
    """Machine-readable counterpart to _data_source_versions_for_report, for
    result.json / database_versions.json: real values or null, never prose,
    so the audit trail can be parsed rather than grepped (review on #303/#327:
    'data_source_versions currently receives English prose ... emit the
    structured form there and keep prose for the Markdown table')."""
    if demo:
        return {
            "clinvar": DEMO_CLINVAR_LABEL,
            "dbsnp": None,
            "omim": None,
            "gnomad": DEMO_GNOMAD_LABEL,
        }
    # source_versions is None only when no VEP batch succeeded this run, i.e.
    # nothing was annotated -- report.md's prose form says as much for gnomAD
    # too (_data_source_versions_for_report's `note` branch), so the
    # structured form must not assert the hardcoded gnomAD constant here
    # either (review on #327, blocking item 2: the two artefacts disagreed).
    if source_versions is None or vep_json:
        return {"clinvar": None, "dbsnp": None, "omim": None, "gnomad": None}
    sv = source_versions
    return {
        "clinvar": sv.get("clinvar"),
        "dbsnp": sv.get("dbsnp"),
        "omim": sv.get("omim"),
        "gnomad": GNOMAD_VERSION_LABEL,
    }


def generate_report(
    classified: list[ClassifiedVariant],
    output_dir: Path,
    demo: bool = False,
    assembly: str = "GRCh38",
    input_path: str = "demo",
    source_versions: dict[str, str] | None = None,
    genes: str | None = None,
    meta: VcfMeta | None = None,
    vep_json: Path | None = None,
) -> None:
    """Generate all output files: report.md, result.json, tables/, figures/, reproducibility/.

    source_versions is the Ensembl data-source versions captured at annotation
    time (see annotate_variants_vep / run_classification); this function makes
    no network call of its own, so regenerating a report from stored
    ClassifiedVariant objects without passing source_versions again correctly
    shows "unavailable" rather than re-fetching today's release for an old run.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)
    (output_dir / "figures").mkdir(exist_ok=True)
    (output_dir / "reproducibility").mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    counts = {c: 0 for c in CLASS_ORDER}
    for cv in classified:
        counts[cv.classification] = counts.get(cv.classification, 0) + 1

    sf_variants = [cv for cv in classified if cv.is_secondary_finding]
    data_sources = _data_source_versions_for_report(demo, source_versions, vep_json)
    structured_versions = _structured_data_source_versions(demo, source_versions, vep_json)
    notes = _input_notes(classified, meta or VcfMeta(), assembly, genes)
    mode = "demo" if demo else "saved-vep" if vep_json else "live"

    _write_markdown_report(classified, counts, sf_variants, output_dir, timestamp, mode, assembly, input_path, data_sources, notes)
    _write_classification_table(classified, output_dir)
    _write_secondary_findings_table(sf_variants, output_dir)
    _write_result_json(classified, counts, sf_variants, output_dir, timestamp, mode, assembly, structured_versions, notes, (meta or VcfMeta()).skipped)
    _write_classification_figure(counts, output_dir)
    _write_reproducibility(output_dir, demo, assembly, input_path, timestamp, structured_versions, genes, vep_json)


def _input_notes(
    classified: list[ClassifiedVariant], meta: VcfMeta, assembly: str, genes: str | None,
) -> list[str]:
    """Plain statements about the input that change how the calls should be read."""
    notes = []
    if meta.assembly is None:
        notes.append(f"The VCF header does not state a genome build; {assembly} was assumed. "
                     "If that is wrong, every call below is wrong.")
    if len(meta.samples) > 1:
        notes.append(f"The VCF has {len(meta.samples)} samples; only the first ({meta.samples[0]}) was read.")
    if meta.skipped:
        notes.append(f"{len(meta.skipped)} allele(s) were not classified (symbolic, breakend or spanning "
                     "deletion): " + ", ".join(s["variant"] for s in meta.skipped[:10])
                     + (", ..." if len(meta.skipped) > 10 else ""))
    failed = [cv for cv in classified if cv.filt not in ("", ".", "PASS")]
    if failed:
        notes.append(f"{len(failed)} variant(s) did not pass the caller's FILTER and are still classified: "
                     + ", ".join(f"{cv.variant_key} ({cv.filt})" for cv in failed[:10])
                     + (", ..." if len(failed) > 10 else ""))
    if genes:
        seen = {cv.evidence.gene.upper() for cv in classified}
        absent = [g.strip() for g in genes.split(",") if g.strip() and g.strip().upper() not in seen]
        if absent:
            notes.append(f"No variant in the input fell in: {', '.join(absent)}. That is not evidence that "
                         "these genes are normal; the VCF does not say whether they were covered.")
    if not classified:
        notes.append("No variant was classified. An empty result is not a negative finding.")
    return notes


def _write_markdown_report(
    classified: list[ClassifiedVariant],
    counts: dict[str, int],
    sf_variants: list[ClassifiedVariant],
    output_dir: Path,
    timestamp: str,
    mode: str,
    assembly: str,
    input_path: str,
    data_sources: dict[str, str],
    notes: list[str],
) -> None:
    lines: list[str] = []
    lines.append("# Clinical Variant Report — ACMG/AMP Classification")
    lines.append("")
    lines.append(f"**Generated**: {timestamp}")
    lines.append(f"**Input**: {Path(input_path).name}")
    lines.append(f"**Assembly**: {assembly}")
    lines.append(f"**Total variants classified**: {len(classified)}")
    mode_label = {"demo": "Demo (pre-cached evidence)", "live": "Live (VEP REST API)",
                  "saved-vep": "Offline (saved VEP result)"}[mode]
    lines.append(f"**Mode**: {mode_label}")
    lines.append("")
    if notes:
        lines.append("## Read This First")
        lines.append("")
        lines.extend(f"- {note}" for note in notes)
        lines.append("")

    lines.append("## Classification Summary")
    lines.append("")
    lines.append("| Classification | Count |")
    lines.append("|----------------|-------|")
    for cls in CLASS_ORDER:
        lines.append(f"| {cls} | {counts.get(cls, 0)} |")
    lines.append(f"| {ABSTAIN_LABEL} | {counts.get(ABSTAIN_LABEL, 0)} |")
    lines.append("")

    withheld = [cv for cv in classified if cv.classification == ABSTAIN_LABEL]
    if withheld:
        lines.append("## Withheld Calls (Self-Audit)")
        lines.append("")
        lines.append("No classification is given for these. Resolve the reason, then re-run.")
        lines.append("")
        lines.append("| Gene | Variant | Position | Genotype | Reason |")
        lines.append("|------|---------|----------|----------|--------|")
        for cv in withheld:
            ev = cv.evidence
            reasons = "; ".join(f"{v.code}: {v.detail}" for v in getattr(cv, "audit_violations", []))
            lines.append(f"| {ev.gene or 'N/A'} | {ev.hgvsp or ev.hgvsc or f'{ev.ref}>{ev.alt}'} | "
                         f"{ev.chrom}:{ev.pos} | {cv.genotype or 'N/A'} | {reasons} |")
        lines.append("")

    discordant = [cv for cv in classified if cv.classification != ABSTAIN_LABEL and cv.clinvar_discordance]
    if discordant:
        lines.append("## Disagrees With ClinVar (Review These By Hand)")
        lines.append("")
        lines.append("The automated call uses 10 of the 28 criteria, so it often cannot reach a class that ")
        lines.append("experts reached with functional, segregation or case data. Where ClinVar has a well-reviewed ")
        lines.append("assertion, it carries more weight than the automated call.")
        lines.append("")
        lines.append("| Gene | Variant | Automated call | ClinVar | Stars | Direction |")
        lines.append("|------|---------|----------------|---------|-------|-----------|")
        for cv in discordant:
            ev = cv.evidence
            lines.append(f"| {ev.gene} | {ev.hgvsp or ev.hgvsc or f'{ev.ref}>{ev.alt}'} | {cv.classification} | "
                         f"{ev.clinvar_significance_text} | {_stars(ev)} | {cv.clinvar_discordance} |")
        lines.append("")

    actionable = [cv for cv in classified if cv.classification in ("Pathogenic", "Likely Pathogenic")]
    if actionable:
        lines.append("## Actionable Variants (Pathogenic / Likely Pathogenic)")
        lines.append("")
        for cv in actionable:
            ev = cv.evidence
            sf_tag = " **[SF]**" if cv.sf_reportable else ""
            lines.append(f"### {ev.gene} — {ev.hgvsp or ev.hgvsc or f'{ev.ref}>{ev.alt}'}{sf_tag}")
            lines.append("")
            lines.append(f"- **Classification**: {cv.classification}")
            lines.append(f"- **Position**: {ev.chrom}:{ev.pos}")
            lines.append(f"- **Genotype**: {cv.genotype or 'N/A'}{f' ({cv.zygosity})' if cv.zygosity else ''}")
            lines.append(f"- **rsID**: {ev.rsid or 'N/A'}")
            lines.append(f"- **Transcript**: {ev.transcript or 'N/A'}")
            lines.append(f"- **Consequence**: {ev.consequence}")
            lines.append(f"- **ClinVar**: {ev.clinvar_significance_text or 'N/A'} (stars: {_stars(ev)})")
            lines.append(f"- **gnomAD AF**: {ev.gnomad_af if ev.gnomad_af is not None else 'N/A'}")
            lines.append(f"- **Evidence codes**: {cv.evidence_summary}")
            lines.append("")
            lines.append("| Criterion | Triggered | Strength | Direction | Source | Why |")
            lines.append("|-----------|-----------|----------|-----------|--------|-----|")
            for c in cv.criteria:
                tick = "Yes" if c.triggered else "No"
                lines.append(f"| {c.code} | {tick} | {c.strength} | {c.direction} | {c.source} | {c.detail} |")
            lines.append("")

    vus_list = [cv for cv in classified if cv.classification == "Uncertain Significance"]
    if vus_list:
        lines.append("## Variants of Uncertain Significance (VUS)")
        lines.append("")
        lines.append("| Gene | Variant | Transcript | Position | gnomAD AF | Evidence Codes | SF Gene |")
        lines.append("|------|---------|------------|----------|-----------|----------------|---------|")
        for cv in vus_list:
            ev = cv.evidence
            af = f"{ev.gnomad_af:.6f}" if ev.gnomad_af is not None else "N/A"
            sf = "Yes" if cv.is_secondary_finding else "No"
            lines.append(f"| {ev.gene} | {ev.hgvsp or ev.hgvsc or f'{ev.ref}>{ev.alt}'} | {ev.transcript or 'N/A'} | {ev.chrom}:{ev.pos} | {af} | {cv.evidence_summary} | {sf} |")
        lines.append("")

    benign_list = [cv for cv in classified if cv.classification in ("Likely Benign", "Benign")]
    if benign_list:
        lines.append("## Benign / Likely Benign Variants")
        lines.append("")
        lines.append("| Gene | Variant | Classification | gnomAD AF | Evidence Codes |")
        lines.append("|------|---------|----------------|-----------|----------------|")
        for cv in benign_list:
            ev = cv.evidence
            af = f"{ev.gnomad_af:.4f}" if ev.gnomad_af is not None else "N/A"
            lines.append(f"| {ev.gene} | {ev.hgvsp or ev.hgvsc or f'{ev.ref}>{ev.alt}'} | {cv.classification} | {af} | {cv.evidence_summary} |")
        lines.append("")

    lines.append("## ACMG SF v3.2 Secondary Findings Screening")
    lines.append("")
    reportable = [cv for cv in sf_variants if cv.sf_reportable]
    lines.append(f"**{len(reportable)}** variant(s) meet the SF v3.2 reporting rule, out of {len(sf_variants)} "
                 f"located in the {len(ACMG_SF_V32_GENES)} listed genes.")
    lines.append("")
    if sf_variants:
        lines.append("| Gene | Variant | Genotype | Classification | Reportable | Why | Evidence Codes |")
        lines.append("|------|---------|----------|----------------|------------|-----|----------------|")
        for cv in sorted(sf_variants, key=lambda v: not v.sf_reportable):
            ev = cv.evidence
            lines.append(f"| {ev.gene} | {ev.hgvsp or ev.hgvsc or f'{ev.ref}>{ev.alt}'} | {cv.genotype or 'N/A'} | "
                         f"{cv.classification} | {'Yes' if cv.sf_reportable else 'No'} | {cv.sf_reason} | {cv.evidence_summary} |")
        lines.append("")
    lines.append("SF v3.3 (2025) adds ABCD1, CYP27A1 and PLN; those three genes are not screened here.")
    lines.append("")

    lines.append("## Methodology")
    lines.append("")
    lines.append("Variants were classified according to the ACMG/AMP 2015 standards and guidelines ")
    lines.append("(Richards et al., *Genet Med* 2015; PMID 25741868). Evidence was collected from Ensembl VEP ")
    lines.append("(consequence annotation, ClinVar, gnomAD colocated frequencies, SIFT, PolyPhen). ")
    lines.append("The ACMG combining rules were applied to assign one of five classifications: ")
    lines.append("Pathogenic, Likely Pathogenic, Uncertain Significance, Likely Benign, or Benign. ")
    lines.append("Secondary findings were screened against ACMG SF v3.2 (Miller et al., 2023; 81 genes).")
    lines.append("")
    lines.append("Evidence code suffixes: SA stand-alone, VS very strong, S strong, M moderate, P supporting.")
    lines.append("")
    lines.append("### Criteria Not Automatically Assessed")
    lines.append("")
    lines.append("Evaluated: PVS1, PM2, PM4, PP3, PP5, BA1, BS1, BP4, BP6, BP7 (10 of 28). ")
    lines.append("PVS1 does not check that loss of function is a disease mechanism for the gene. ")
    lines.append("The other 18 need data this tool does not have and were not evaluated:")
    lines.append("")
    lines.append("- **PS1/PM5**: Other established variants at the same residue (requires a residue-level ClinVar lookup)")
    lines.append("- **PM1**: Hot spot or critical domain (requires curated gene-specific data)")
    lines.append("- **PS2/PM6**: De novo status (requires parental samples)")
    lines.append("- **PS3/BS3**: Functional studies (requires experimental data)")
    lines.append("- **PS4**: Case-control prevalence (requires cohort data)")
    lines.append("- **PM3**: In trans with pathogenic variant (requires phased data)")
    lines.append("- **PP1/BS4**: Family segregation (requires pedigree)")
    lines.append("- **PP2/BP1**: Gene-level missense constraint (requires curated gene-specific data)")
    lines.append("- **PP4**: Phenotype specificity (requires HPO terms)")
    lines.append("- **BP2/BP3/BP5/BS2**: Require additional contextual data")
    lines.append("")

    lines.append("## Data Sources")
    lines.append("")
    lines.append("| Source | Version / Release |")
    lines.append("|--------|-------------------|")
    lines.append(f"| ClinVar | {data_sources['ClinVar']} |")
    lines.append(f"| gnomAD | {data_sources['gnomAD']} |")
    vep_source = {"demo": "saved demo evidence", "live": "REST API", "saved-vep": "the saved VEP result you supplied"}[mode]
    lines.append(f"| Ensembl VEP | {vep_source}, assembly {assembly} |")
    lines.append("| ACMG SF list | v3.2 (Miller et al., 2023; 81 genes) |")
    lines.append("")

    lines.append("## Limitations")
    lines.append("")
    lines.append("- Not all 28 ACMG/AMP criteria can be evaluated automatically; manual review is recommended for actionable variants")
    lines.append("- In silico predictor scores may not be available for all variants")
    lines.append("- ClinVar assertions reflect submitter interpretations and may change over time")
    lines.append("- gnomAD does not include all populations equally; AF may underestimate prevalence in underrepresented groups")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append(f"*{DISCLAIMER}*")
    lines.append("")

    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def _stars(ev: VariantEvidence) -> str:
    return str(ev.clinvar_review_stars) if ev.clinvar_stars_known else "not supplied"


def _write_classification_table(classified: list[ClassifiedVariant], output_dir: Path) -> None:
    table_path = output_dir / "tables" / "acmg_classifications.tsv"
    with open(table_path, "w", newline="") as fh:
        writer = csv.writer(fh, delimiter="\t")
        writer.writerow([
            "chrom", "pos", "ref", "alt", "rsid", "gene", "consequence",
            "clinvar_significance", "clinvar_stars", "gnomad_af",
            "cadd_phred", "acmg_classification", "acmg_short",
            "evidence_codes", "is_secondary_finding",
            "genotype", "zygosity", "filter", "sf_reportable", "clinvar_discordance", "audit_codes",
        ])
        for cv in classified:
            ev = cv.evidence
            writer.writerow([
                ev.chrom, ev.pos, ev.ref, ev.alt, ev.rsid, ev.gene,
                ev.consequence, ev.clinvar_significance_text,
                ev.clinvar_review_stars if ev.clinvar_stars_known else "",
                ev.gnomad_af if ev.gnomad_af is not None else "",
                ev.cadd_phred if ev.cadd_phred is not None else "",
                cv.classification, CLASS_SHORT.get(cv.classification, "WITHHELD"),
                cv.evidence_summary, cv.is_secondary_finding,
                cv.genotype, cv.zygosity, cv.filt, cv.sf_reportable, cv.clinvar_discordance,
                ";".join(v.code for v in getattr(cv, "audit_violations", [])),
            ])


def _write_secondary_findings_table(sf_variants: list[ClassifiedVariant], output_dir: Path) -> None:
    table_path = output_dir / "tables" / "secondary_findings.tsv"
    with open(table_path, "w", newline="") as fh:
        writer = csv.writer(fh, delimiter="\t")
        writer.writerow([
            "gene", "chrom", "pos", "ref", "alt", "consequence",
            "acmg_classification", "evidence_codes", "genotype", "reportable", "reason",
        ])
        for cv in sf_variants:
            ev = cv.evidence
            writer.writerow([
                ev.gene, ev.chrom, ev.pos, ev.ref, ev.alt,
                ev.consequence, cv.classification, cv.evidence_summary,
                cv.genotype, cv.sf_reportable, cv.sf_reason,
            ])


def _write_result_json(
    classified: list[ClassifiedVariant],
    counts: dict[str, int],
    sf_variants: list[ClassifiedVariant],
    output_dir: Path,
    timestamp: str,
    mode: str,
    assembly: str,
    data_source_versions: dict[str, str | None],
    notes: list[str],
    skipped: list[dict[str, str]],
) -> None:
    result = {
        "tool": "ClawBio Clinical Variant Reporter",
        "version": VERSION,
        "framework": "ACMG/AMP 2015 (Richards et al., PMID 25741868)",
        "sf_list": "ACMG SF v3.2 (Miller et al., 2023)",
        "assembly": assembly,
        "timestamp": timestamp,
        "mode": mode,
        "criteria_evaluated": ["PVS1", "PM2", "PM4", "PP3", "PP5", "BA1", "BS1", "BP4", "BP6", "BP7"],
        "data_source_versions": data_source_versions,
        "total_variants": len(classified),
        "classification_counts": counts,
        "secondary_findings_count": len(sf_variants),
        "secondary_findings_reportable_count": sum(cv.sf_reportable for cv in sf_variants),
        "clinvar_discordance_count": sum(
            cv.classification != ABSTAIN_LABEL and bool(cv.clinvar_discordance) for cv in classified),
        "input_notes": notes,
        "not_classified": skipped,
        "variants": [
            {
                "chrom": cv.evidence.chrom,
                "pos": cv.evidence.pos,
                "ref": cv.evidence.ref,
                "alt": cv.evidence.alt,
                "rsid": cv.evidence.rsid,
                "gene": cv.evidence.gene,
                "hgvsc": cv.evidence.hgvsc,
                "hgvsp": cv.evidence.hgvsp,
                "transcript": cv.evidence.transcript,
                "genotype": cv.genotype,
                "zygosity": cv.zygosity,
                "filter": cv.filt,
                "consequence": cv.evidence.consequence,
                "clinvar_significance": cv.evidence.clinvar_significance_text,
                "clinvar_review_stars": cv.evidence.clinvar_review_stars if cv.evidence.clinvar_stars_known else None,
                "gnomad_af": cv.evidence.gnomad_af,
                "classification": cv.classification,
                "abstained": cv.classification == ABSTAIN_LABEL,
                "audit_violations": [
                    {"code": v.code, "detail": v.detail}
                    for v in getattr(cv, "audit_violations", [])
                ],
                "is_secondary_finding": cv.is_secondary_finding,
                "sf_reportable": cv.sf_reportable,
                "sf_reason": cv.sf_reason,
                "clinvar_discordance": cv.clinvar_discordance if cv.classification != ABSTAIN_LABEL else "",
                "triggered_criteria": cv.triggered_codes,
                "evidence_summary": cv.evidence_summary,
            }
            for cv in classified
        ],
        "disclaimer": DISCLAIMER,
    }
    (output_dir / "result.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8",
    )


def _write_classification_figure(counts: dict[str, int], output_dir: Path) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        labels = [*CLASS_SHORT.values(), "Withheld"]
        values = [counts.get(c, 0) for c in [*CLASS_ORDER, ABSTAIN_LABEL]]
        colours = ["#d32f2f", "#ff9800", "#9e9e9e", "#4caf50", "#2196f3", "#424242"]

        fig, ax = plt.subplots(figsize=(8, 4))
        bars = ax.bar(labels, values, color=colours, edgecolor="white", linewidth=0.8)
        ax.set_ylabel("Variant count")
        ax.set_title("ACMG Classification Summary")
        ax.set_ylim(0, max(values) + 2 if values else 5)

        for bar, val in zip(bars, values):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                        str(val), ha="center", va="bottom", fontweight="bold")

        fig.tight_layout()
        fig.savefig(output_dir / "figures" / "classification_summary.png", dpi=150)
        plt.close(fig)
    except ImportError:
        pass


def _write_reproducibility(
    output_dir: Path,
    demo: bool,
    assembly: str,
    input_path: str,
    timestamp: str,
    data_source_versions: dict[str, str | None],
    genes: str | None = None,
    vep_json: Path | None = None,
) -> None:
    cmd = ["python", "skills/clinical-variant-reporter/clinical_variant_reporter.py"]
    cmd += ["--demo"] if demo else ["--input", input_path]
    cmd += ["--output", str(output_dir), "--assembly", assembly]
    if genes:
        cmd += ["--genes", genes]
    if vep_json:
        cmd += ["--vep-json", str(vep_json)]
    write_commands_sh(output_dir, shlex.join(cmd))
    write_environment_yml(
        output_dir, "clawbio-clinical-variant-reporter", ["requests>=2.31", "matplotlib>=3.7"],
    )

    db_versions = {
        "acmg_framework": "Richards et al. 2015 (PMID 25741868)",
        "sf_list": "ACMG SF v3.2 (Miller et al. 2023)",
        "sf_gene_count": len(ACMG_SF_V32_GENES),
        "annotation_backend": "demo_cache" if demo else f"saved VEP result ({assembly})" if vep_json else f"Ensembl VEP REST ({assembly})",
        "data_source_versions": data_source_versions,
        "generated": timestamp,
    }
    (output_dir / "reproducibility" / "database_versions.json").write_text(
        json.dumps(db_versions, indent=2), encoding="utf-8",
    )
    # Explicit list, not a glob: a reused output dir may hold stale files. Missing ones (no matplotlib) are skipped.
    outputs = [
        "report.md", "result.json",
        "tables/acmg_classifications.tsv", "tables/secondary_findings.tsv",
        "figures/classification_summary.png",
        "reproducibility/environment.yml", "reproducibility/database_versions.json",
    ]
    write_checksums([output_dir / f for f in outputs], output_dir, anchor=output_dir)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clinical Variant Reporter — ACMG/AMP 2015 classification",
    )
    parser.add_argument("--input", type=str, help="Input VCF/BCF file path")
    parser.add_argument("--output", type=str, help="Output directory for reports")
    parser.add_argument("--demo", action="store_true", help="Run with the built-in 20-variant demo panel")
    parser.add_argument("--genes", type=str, help="Comma-separated gene list to filter (e.g. BRCA1,BRCA2)")
    parser.add_argument("--assembly", type=str, default="GRCh38", choices=["GRCh37", "GRCh38"])
    parser.add_argument("--vep-json", type=str,
                        help="Use a saved VEP result (REST response or `vep --json` output) instead of the network")

    args = parser.parse_args()

    if not args.demo and not args.input:
        parser.error("Provide --input <vcf> or --demo")
    if not args.output:
        parser.error("Provide --output <directory>")
    if args.demo and args.vep_json:
        parser.error("--vep-json cannot be combined with --demo")

    vcf_path = DEMO_VCF if args.demo else Path(args.input)
    vep_json = Path(args.vep_json) if args.vep_json else None
    for path in filter(None, (vcf_path, vep_json)):
        if not path.is_file():
            print(f"ERROR: Input file not found: {path}", file=sys.stderr)
            sys.exit(1)

    print(f"[CVR] Parsing VCF: {vcf_path}")
    try:
        records, meta = read_vcf(vcf_path)
    except (ValueError, OSError, EOFError) as exc:
        print(f"ERROR: could not read {vcf_path}: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"[CVR] Found {len(records)} variant record(s)")
    assembly = "GRCh38" if args.demo else args.assembly
    if meta.assembly and meta.assembly != assembly:
        print(f"ERROR: the VCF header says {meta.assembly} but --assembly is {assembly}. Coordinates would be "
              f"looked up in the wrong place. Re-run with --assembly {meta.assembly}.", file=sys.stderr)
        sys.exit(1)

    gene_filter = None
    if args.genes:
        gene_filter = {g.strip() for g in args.genes.split(",") if g.strip()}
        print(f"[CVR] Filtering to genes: {', '.join(sorted(gene_filter))}")

    if not args.demo and not vep_json:
        print(f"[CVR] Sending {len(records)} variant position(s) and alleles to {_ensembl_rest_host(assembly)}")
    print(f"[CVR] Running ACMG classification ({'demo' if args.demo else 'saved VEP' if vep_json else 'live'} mode)...")
    try:
        classified, source_versions = run_classification(
            records, demo=args.demo, gene_filter=gene_filter, assembly=assembly, vep_json=vep_json,
        )
    except (RuntimeError, ValueError) as exc:
        cause = f" Cause: {exc.__cause__}" if exc.__cause__ else ""
        print(f"ERROR: {exc}{cause}\nNo report was written, and nothing was classified.", file=sys.stderr)
        sys.exit(1)

    output_dir = Path(args.output)
    if output_dir.exists() and any(output_dir.iterdir()):
        print(f"WARNING: Output directory '{output_dir}' is not empty — files may be overwritten.", file=sys.stderr)
    print(f"[CVR] Generating report in: {output_dir}")
    generate_report(
        classified, output_dir, demo=args.demo, assembly=assembly, input_path=str(vcf_path),
        source_versions=source_versions, genes=args.genes, meta=meta, vep_json=vep_json,
    )

    print("[CVR] Classification complete:")
    for cls in [*CLASS_ORDER, ABSTAIN_LABEL]:
        print(f"       {cls}: {sum(cv.classification == cls for cv in classified)}")
    print(f"       Disagree with ClinVar: "
          f"{sum(cv.classification != ABSTAIN_LABEL and bool(cv.clinvar_discordance) for cv in classified)}")
    print(f"       Reportable secondary findings (SF v3.2): {sum(cv.sf_reportable for cv in classified)}")
    print(f"[CVR] Report written to: {output_dir / 'report.md'}")


if __name__ == "__main__":
    main()
