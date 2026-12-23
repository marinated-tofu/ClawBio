#!/usr/bin/env python3
"""variant-annotation: annotate VCF variants and summarize prioritized findings."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import requests

try:
    pysam = importlib.import_module("pysam")
except ImportError:  # pragma: no cover - handled at runtime in main()
    pysam = None

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.checksums import sha256_file
from clawbio.common.report import (
    DISCLAIMER,
    generate_report_footer,
    generate_report_header,
    skill_version,
    write_result_json,
)


SKILL_NAME = "variant-annotation"
SKILL_VERSION = skill_version(__file__)
SKILL_DIR = Path(__file__).resolve().parent
DEFAULT_DEMO_INPUT = SKILL_DIR / "example_data" / "synthetic_clinvar_panel.vcf"
DEMO_VEP_JSON = SKILL_DIR / "example_data" / "demo_vep_response.json"

# The main host serves GRCh38 only and ignores an `assembly` parameter; GRCh37 has its own host.
VEP_BASE_URLS = {
    "GRCh38": "https://rest.ensembl.org",
    "GRCh37": "https://grch37.rest.ensembl.org",
}
VEP_BASE_URL = VEP_BASE_URLS["GRCh38"]
VEP_ENDPOINT = "vep/homo_sapiens/region"
DEFAULT_ASSEMBLY = "GRCh38"
DEFAULT_BATCH_SIZE = 200
DEFAULT_TIMEOUT = 30
RATE_INTERVAL = 1.0 / 15.0
DEFAULT_CACHE_TTL = 86400
DEFAULT_CACHE_DIR = Path.home() / ".clawbio" / "variant_annotation_cache"
RARE_AF = 0.001
# Lengths of a few chromosomes, to recognise the build from ##contig lines.
CONTIG_LENGTHS = {
    "GRCh37": {"1": 249250621, "2": 243199373, "13": 115169878, "17": 81195210, "X": 155270560},
    "GRCh38": {"1": 248956422, "2": 242193529, "13": 114364328, "17": 83257441, "X": 156040895},
}
USER_AGENT = f"ClawBio-VariantAnnotation/{SKILL_VERSION}"

CLINVAR_PATHOGENIC_TERMS = {
    "pathogenic",
    "likely_pathogenic",
    "pathogenic/likely_pathogenic",
    "likely_pathogenic/pathogenic",
}

SEVERITY_RANKING = [
    "transcript_ablation",
    "splice_acceptor_variant",
    "splice_donor_variant",
    "stop_gained",
    "frameshift_variant",
    "stop_lost",
    "start_lost",
    "transcript_amplification",
    "feature_elongation",
    "feature_truncation",
    "inframe_insertion",
    "inframe_deletion",
    "missense_variant",
    "protein_altering_variant",
    "splice_donor_5th_base_variant",
    "splice_region_variant",
    "splice_donor_region_variant",
    "splice_polypyrimidine_tract_variant",
    "incomplete_terminal_codon_variant",
    "start_retained_variant",
    "stop_retained_variant",
    "synonymous_variant",
    "coding_sequence_variant",
    "mature_miRNA_variant",
    "5_prime_UTR_variant",
    "3_prime_UTR_variant",
    "non_coding_transcript_exon_variant",
    "intron_variant",
    "NMD_transcript_variant",
    "non_coding_transcript_variant",
    "coding_transcript_variant",
    "upstream_gene_variant",
    "downstream_gene_variant",
    "TFBS_ablation",
    "TFBS_amplification",
    "TF_binding_site_variant",
    "regulatory_region_ablation",
    "regulatory_region_amplification",
    "regulatory_region_variant",
    "intergenic_variant",
]
SEVERITY_INDEX = {term: idx for idx, term in enumerate(SEVERITY_RANKING)}

ANNOTATED_COLUMNS = [
    "input_id",
    "chrom",
    "pos",
    "ref",
    "alt",
    "genotype",
    "zygosity",
    "filter",
    "gene",
    "gene_id",
    "feature_type",
    "feature_id",
    "consequence",
    "all_consequences",
    "impact",
    "impact_tier",
    "consequence_severity_rank",
    "hgvsc",
    "hgvsp",
    "clinvar_significance",
    "clinvar_bucket",
    "clinvar_accessions",
    "is_rare",
    "gnomad_af",
    "global_af",
    "max_af",
    "min_af",
    "highest_frequency_population",
    "population_frequency_spread",
    "population_freq_summary",
    "population_outlier_flag",
    "variant_class",
    "existing_variation",
    "priority_score",
    "priority_bucket",
    "review_reasons",
    "clinically_relevant",
    "vep_status",
    "warning",
]

IMPACT_SCORES = {
    "HIGH": 4,
    "MODERATE": 3,
    "LOW": 2,
    "MODIFIER": 1,
}

CLINVAR_BUCKET_SCORES = {
    "pathogenic_or_likely_pathogenic": 4,
    "conflicting": 2,
    "risk_factor": 2,
    "drug_response": 2,
    "other_or_uncertain": 1,
    "benign_or_likely_benign": 0,
}


class VEPClient:
    """Rate-limited, caching client for Ensembl VEP POST requests."""

    def __init__(
        self,
        cache_dir: Path = DEFAULT_CACHE_DIR,
        use_cache: bool = True,
        timeout: int = DEFAULT_TIMEOUT,
        cache_ttl: int = DEFAULT_CACHE_TTL,
        rate_interval: float = RATE_INTERVAL,
    ):
        self.cache_dir = cache_dir
        self.use_cache = use_cache
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self.rate_interval = rate_interval
        self._last_request_time = 0.0

        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            }
        )

        if self.use_cache:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _throttle(self) -> None:
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_interval:
            time.sleep(self.rate_interval - elapsed)
        self._last_request_time = time.time()

    def _cache_key(
        self, endpoint: str, params: dict[str, Any], payload: dict[str, Any]
    ) -> str:
        raw = f"POST|{endpoint}|{json.dumps(params, sort_keys=True)}|{json.dumps(payload, sort_keys=True)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]

    def _get_cached(self, key: str) -> Any | None:
        if not self.use_cache:
            return None
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text())
        except json.JSONDecodeError:
            return None
        cached_at = payload.get("_cached_at", 0)
        if time.time() - cached_at >= self.cache_ttl:
            return None
        return payload.get("response")

    def _set_cached(self, key: str, response_data: Any) -> None:
        if not self.use_cache:
            return
        path = self.cache_dir / f"{key}.json"
        path.write_text(
            json.dumps(
                {"_cached_at": time.time(), "response": response_data},
                indent=2,
                default=str,
            )
        )

    def annotate_batch(
        self, variant_strings: list[str], assembly: str = DEFAULT_ASSEMBLY
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "canonical": 1,
            "variant_class": 1,
            "hgvs": 1,
            "vcf_string": 1,
            "af_gnomad": 1,
            "af": 1,
            "mane": 1,
        }
        url = f"{VEP_BASE_URLS[assembly]}/{VEP_ENDPOINT}"
        payload = {"variants": variant_strings}
        cache_key = self._cache_key(url, params, payload)
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        self._throttle()
        response = self.session.post(
            url, params=params, json=payload, timeout=self.timeout
        )
        if response.status_code == 429:
            retry_after = float(response.headers.get("Retry-After", "2"))
            time.sleep(retry_after)
            response = self.session.post(
                url, params=params, json=payload, timeout=self.timeout
            )

        response.raise_for_status()
        data = response.json()
        self._set_cached(cache_key, data)
        return data


class SavedVEPClient:
    """Answers from a saved VEP result (REST response, or `vep --json` lines). No network."""

    def __init__(self, path: Path, assembly: str = DEFAULT_ASSEMBLY):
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
        self.entries = entries

    def annotate_batch(self, variant_strings: list[str], assembly: str = DEFAULT_ASSEMBLY) -> list[dict[str, Any]]:
        return self.entries


def assembly_from_header(header_text: str) -> str | None:
    """GRCh37 or GRCh38 when the VCF header names or implies one, else None."""
    found: set[str] = set()
    for line in header_text.splitlines():
        lowered = line.lower()
        if lowered.startswith("##reference") or "assembly=" in lowered:
            if re.search(r"grch38|hg38|hs38|b38", lowered):
                found.add("GRCh38")
            elif re.search(r"grch37|hg19|hs37|b37", lowered):
                found.add("GRCh37")
        contig = re.match(r"##contig=<.*?ID=(?:chr)?([^,>]+).*?length=(\d+)", line)
        if contig:
            found.update(a for a, lengths in CONTIG_LENGTHS.items() if lengths.get(contig[1]) == int(contig[2]))
    if len(found) > 1:
        raise ValueError("the VCF header names both GRCh37 and GRCh38")
    return found.pop() if found else None


def read_vcf_header(input_path: Path) -> str:
    with pysam.VariantFile(str(input_path)) as vcf:
        return str(vcf.header)


def zygosity_for(alleles: Any, alt_index: int) -> str:
    """het, hom, hemi, not_carried, no_call or "" (no genotype) for one ALT allele."""
    if not alleles:
        return ""
    if any(a is None for a in alleles):
        return "no_call"
    copies = sum(a == alt_index for a in alleles)
    if copies == 0:
        return "not_carried"
    if len(alleles) == 1:
        return "hemi"
    return "hom" if copies == len(alleles) else "het"


def parse_vcf(input_path: Path) -> list[dict[str, Any]]:
    """Parse a single-sample or multi-sample VCF via pysam."""
    records: list[dict[str, Any]] = []

    if pysam is None:
        raise ImportError(
            "pysam is required for VCF parsing. Install it with `pip install pysam`."
        )

    with pysam.VariantFile(str(input_path)) as vcf:
        sample_names = list(vcf.header.samples)
        sample_name = sample_names[0] if sample_names else None

        for record in vcf:
            genotype = extract_genotype(record, sample_name)
            variant_id = (
                record.id
                or f"{record.chrom}:{record.pos}:{record.ref}:{','.join(record.alts or [])}"
            )

            alleles = record.samples[sample_name].get("GT") if sample_name else None
            for alt_index, alt in enumerate(record.alts or [], start=1):
                if alt in ("<NON_REF>", "<*>"):  # gVCF placeholder: no variant was seen here
                    continue
                records.append(
                    {
                        "input_id": variant_id,
                        "chrom": str(record.chrom),
                        "pos": int(record.pos),
                        "ref": record.ref,
                        "alt": alt,
                        "qual": record.qual,
                        "filter": list(record.filter.keys()),
                        "info": {
                            key: normalise_info_value(value)
                            for key, value in record.info.items()
                        },
                        "sample_name": sample_name,
                        "genotype": genotype,
                        "zygosity": zygosity_for(alleles, alt_index),
                    }
                )

    return records


def extract_genotype(record: Any, sample_name: str | None) -> str:
    if not sample_name:
        return "."

    sample = record.samples.get(sample_name)
    if sample is None:
        return "."

    alleles = sample.get("GT")
    if not alleles:
        return "."

    rendered: list[str] = []
    all_alleles = (record.ref,) + tuple(record.alts or ())
    for allele_index in alleles:
        if allele_index is None:
            rendered.append(".")
        elif 0 <= allele_index < len(all_alleles):
            rendered.append(str(all_alleles[allele_index]))
        else:
            rendered.append(".")

    phased = bool(sample.phased)
    delimiter = "|" if phased else "/"
    return delimiter.join(rendered)


def normalise_info_value(value: Any) -> Any:
    if isinstance(value, tuple):
        return [normalise_info_value(item) for item in value]
    return value


def batch_variants(
    records: list[dict[str, Any]], batch_size: int = DEFAULT_BATCH_SIZE
) -> list[list[dict[str, Any]]]:
    return [records[i : i + batch_size] for i in range(0, len(records), batch_size)]


def minimal_alleles(pos: int, ref: str, alt: str) -> tuple[int, str, str]:
    """Drop shared trailing then leading bases. REF=CTT ALT=CT is a one-base deletion.

    Either allele can come back empty; the position is then the first deleted base, or
    the base after the insertion point.
    """
    ref, alt = ref.upper(), alt.upper()
    while len(ref) > 1 and len(alt) > 1 and ref[-1] == alt[-1]:
        ref, alt = ref[:-1], alt[:-1]
    while ref and alt and ref[0] == alt[0]:
        pos, ref, alt = pos + 1, ref[1:], alt[1:]
    return pos, ref, alt


def is_sequence_allele(record: dict[str, Any]) -> bool:
    """False for <DEL>, breakends and `*`, which the region endpoint cannot take."""
    return bool(re.fullmatch(r"[ACGTN]+", str(record["ref"]).upper()) and re.fullmatch(r"[ACGTN]+", str(record["alt"]).upper()))


def build_vep_variant_string(record: dict[str, Any]) -> str:
    chrom = str(record["chrom"]).removeprefix("chr")
    chrom = "MT" if chrom == "M" else chrom
    pos, ref, alt = minimal_alleles(int(record["pos"]), str(record["ref"]), str(record["alt"]))
    # Ensembl writes an insertion with end = start - 1.
    return f"{chrom} {pos} {pos + len(ref) - 1} {ref or '-'}/{alt or '-'} +"


def vep_input_key(text: str) -> tuple[str, ...]:
    """Match a VEP result to its variant: a region string, or the VCF line `vep --json` echoes."""
    parts = text.split()
    if len(parts) >= 5 and "/" not in parts[3]:
        pos, ref, alt = minimal_alleles(int(parts[1]), parts[3], parts[4])
        return (parts[0].removeprefix("chr"), str(pos), str(pos + len(ref) - 1), f"{ref or '-'}/{alt or '-'}")
    return (parts[0].removeprefix("chr"), *parts[1:3], parts[3].upper()) if len(parts) >= 4 else tuple(parts)


def consequence_rank(term: str) -> int:
    return SEVERITY_INDEX.get(term, len(SEVERITY_INDEX) + 100)


def choose_best_annotation(entry: dict[str, Any]) -> dict[str, Any]:
    candidates: list[dict[str, Any]] = []

    for feature_type, consequences in (
        ("transcript", entry.get("transcript_consequences", [])),
        ("regulatory", entry.get("regulatory_feature_consequences", [])),
        ("motif", entry.get("motif_feature_consequences", [])),
        ("intergenic", entry.get("intergenic_consequences", [])),
    ):
        for consequence in consequences:
            terms = consequence.get("consequence_terms", []) or [
                entry.get("most_severe_consequence", "")
            ]
            best_term = min(terms, key=consequence_rank)
            candidates.append(
                {
                    "feature_type": feature_type,
                    "feature_id": consequence.get("transcript_id")
                    or consequence.get("regulatory_feature_id")
                    or consequence.get("motif_feature_id")
                    or "",
                    "gene": consequence.get("gene_symbol")
                    or consequence.get("gene_id")
                    or "",
                    "gene_id": consequence.get("gene_id", ""),
                    "consequence": best_term,
                    "impact": consequence.get("impact", entry.get("impact", "")),
                    "hgvsc": consequence.get("hgvsc", ""),
                    "hgvsp": consequence.get("hgvsp", ""),
                    "canonical": int(bool(consequence.get("canonical"))),
                    "mane": int(
                        bool(
                            consequence.get("mane_select")
                            or consequence.get("mane_plus_clinical")
                        )
                    ),
                }
            )

    if candidates:
        candidates.sort(
            key=lambda item: (
                consequence_rank(item["consequence"]),
                -item["mane"],
                -item["canonical"],
                item["gene"] == "",
            )
        )
        return candidates[0]

    return {
        "feature_type": "",
        "feature_id": "",
        "gene": "",
        "gene_id": "",
        "consequence": entry.get("most_severe_consequence", ""),
        "impact": entry.get("impact", ""),
        "hgvsc": "",
        "hgvsp": "",
        "canonical": 0,
        "mane": 0,
    }


def collect_consequences(entry: dict[str, Any]) -> list[str]:
    consequences: list[str] = []
    for key in (
        "transcript_consequences",
        "regulatory_feature_consequences",
        "motif_feature_consequences",
        "intergenic_consequences",
    ):
        for consequence in entry.get(key, []):
            for term in ensure_list(consequence.get("consequence_terms")):
                if term and term not in consequences:
                    consequences.append(str(term))
    if not consequences and entry.get("most_severe_consequence"):
        consequences.append(str(entry["most_severe_consequence"]))
    return consequences


def allele_clinvar_terms(colocated: dict[str, Any], allele: str) -> tuple[list[str], bool]:
    """ClinVar terms for exactly this allele, and whether they are known to be for it.

    `clin_sig` merges every allele at the position, so it is used only when no other
    allele is listed there.
    """
    by_allele = colocated.get("clin_sig_allele")
    if isinstance(by_allele, str) and by_allele.strip():
        terms = []
        for item in by_allele.split(";"):
            name, _, term = item.partition(":")
            # VEP writes a deleted allele as "" or "-".
            if term.strip() and (name.strip().upper() or "-") == allele:
                terms.append(term.strip().replace(" ", "_"))
        return terms, True
    site = [str(v).strip().replace(" ", "_") for v in ensure_list(colocated.get("clin_sig")) if str(v).strip()]
    alternatives = str(colocated.get("allele_string") or "").upper().split("/")[1:]
    if site and len(alternatives) > 1:
        return [], False
    return site, True


def extract_clinvar_fields(entry: dict[str, Any], allele: str | None = None) -> dict[str, str]:
    allele = allele if allele is not None else str(entry.get("allele_string") or "").upper().split("/")[-1]
    significances: list[str] = []
    accessions: list[str] = []
    warning = ""

    for colocated in entry.get("colocated_variants", []):
        terms, resolved = allele_clinvar_terms(colocated, allele)
        significances.extend(terms)
        if not resolved:
            warning = "ClinVar terms at this position could not be tied to this allele"
        for key in ("clinvar_accession", "clinvar_id", "id"):
            raw = colocated.get(key)
            if raw is None:
                continue
            if key == "id" and not str(raw).startswith("rs"):
                continue
            accessions.append(str(raw))

    return {
        "clinvar_significance": join_unique(significances),
        "clinvar_accessions": join_unique(accessions),
        "warning": warning,
    }


GNOMAD_OVERALL = ("gnomade", "gnomadg", "gnomad", "gnomad_af")


def extract_frequency_fields(entry: dict[str, Any], alt: str) -> dict[str, Any]:
    alt_key = alt.upper() or "-"
    population_freqs: dict[str, float] = {}

    for colocated in entry.get("colocated_variants", []):
        for key, freqs in (colocated.get("frequencies") or {}).items():
            if key.upper() != alt_key or not isinstance(freqs, dict):
                continue
            for label, value in freqs.items():
                numeric = to_float(value)
                if numeric is not None:
                    population_freqs[label] = numeric

        for label, value in colocated.items():
            if not isinstance(value, (int, float, str)) or "af" not in label.lower():
                continue
            numeric = to_float(value)
            if numeric is not None:
                population_freqs[label] = numeric

    highest_population = ""
    min_af = None
    spread = None
    if population_freqs:
        highest_population = max(population_freqs.items(), key=lambda item: item[1])[0]
        min_af = min(population_freqs.values())
        spread = max(population_freqs.values()) - min_af

    # Exomes and genomes each give an overall frequency. Use the higher: a population with
    # no copies reads 0 and says nothing about how common the allele is.
    overall = [value for label, value in population_freqs.items() if label.lower() in GNOMAD_OVERALL]
    gnomad_af = max(overall) if overall else None
    return {
        "gnomad_af": gnomad_af,
        "global_af": gnomad_af if gnomad_af is not None else population_freqs.get("af"),
        "max_af": max(population_freqs.values()) if population_freqs else None,
        "min_af": min_af,
        "highest_frequency_population": highest_population,
        "population_frequency_spread": spread,
        "population_freq_summary": summarize_population_frequencies(population_freqs),
        "population_outlier_flag": spread is not None and spread >= 0.05,
    }


def ensure_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def join_unique(values: list[str]) -> str:
    unique = []
    for value in values:
        if value and value not in unique:
            unique.append(value)
    return ";".join(unique)


def to_float(value: Any) -> float | None:
    try:
        if value in (None, "", "."):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def clinvar_terms(significance: str) -> set[str]:
    return {part.strip(" _").lower() for part in re.split(r"[;/&,]", significance or "") if part.strip(" _")}


def has_pathogenic_clinvar(significance: str) -> bool:
    return bool(clinvar_terms(significance) & CLINVAR_PATHOGENIC_TERMS)


def classify_clinvar_bucket(significance: str) -> str:
    terms = clinvar_terms(significance)
    pathogenic = has_pathogenic_clinvar(significance)
    benign = bool(terms & {"benign", "likely_benign"})
    # VEP lists every submission, so one position can carry both answers.
    if any("conflict" in term for term in terms) or (pathogenic and benign):
        return "conflicting"
    if pathogenic:
        return "pathogenic_or_likely_pathogenic"
    if any("risk_factor" in term or "risk factor" in term for term in terms):
        return "risk_factor"
    if any("drug_response" in term or "drug response" in term for term in terms):
        return "drug_response"
    if benign:
        return "benign_or_likely_benign"
    return "other_or_uncertain"


def impact_tier(impact: str) -> str:
    impact = (impact or "").upper()
    return impact if impact in IMPACT_SCORES else "UNKNOWN"


def is_rare_variant(gnomad_af: float | None) -> bool:
    return gnomad_af is not None and gnomad_af < RARE_AF


def summarize_population_frequencies(population_freqs: dict[str, float]) -> str:
    if not population_freqs:
        return ""
    ordered = sorted(population_freqs.items(), key=lambda item: (-item[1], item[0]))
    return ";".join(f"{label}={value:.6g}" for label, value in ordered)


def review_reasons_for(annotation: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    if not is_carried(annotation):
        return [annotation["zygosity"]]
    if annotation.get("clinically_relevant"):
        reasons.append("rare_pathogenic_clinvar" if annotation.get("gnomad_af") is not None
                       else "pathogenic_clinvar_no_gnomad_record")
    elif annotation.get("clinvar_bucket") == "pathogenic_or_likely_pathogenic":
        reasons.append("pathogenic_clinvar_not_rare")
    if annotation.get("filter"):
        reasons.append("failed_filter")
    if annotation.get("impact_tier") == "HIGH":
        reasons.append("high_impact")
    if annotation.get("impact_tier") == "MODERATE":
        reasons.append("moderate_impact")
    if annotation.get("population_outlier_flag"):
        reasons.append("population_frequency_outlier")
    bucket = annotation.get("clinvar_bucket")
    if bucket in {"risk_factor", "drug_response", "conflicting"}:
        reasons.append(bucket)
    return reasons


def compute_priority(annotation: dict[str, Any]) -> tuple[int, str, list[str]]:
    score = 0
    score += IMPACT_SCORES.get(annotation.get("impact_tier", ""), 0) * 10
    score += CLINVAR_BUCKET_SCORES.get(annotation.get("clinvar_bucket", ""), 0) * 15
    if annotation.get("is_rare"):
        score += 20
    if annotation.get("population_outlier_flag"):
        score += 10
    if not is_carried(annotation):
        return 0, "Not carried" if annotation["zygosity"] == "not_carried" else "No call", review_reasons_for(annotation)
    severity_rank = annotation.get("consequence_severity_rank")
    if isinstance(severity_rank, int):
        score += max(0, 40 - min(severity_rank, 40))

    reasons = review_reasons_for(annotation)

    if annotation.get("clinically_relevant"):
        bucket = "Tier 1"
    elif annotation.get("clinvar_bucket") == "pathogenic_or_likely_pathogenic":
        bucket = "Tier 2"
    elif annotation.get("impact_tier") in {"HIGH", "MODERATE"} and (
        annotation.get("is_rare")
        or annotation.get("clinvar_bucket") in {"conflicting", "other_or_uncertain"}
    ):
        bucket = "Tier 2"
    elif annotation.get("clinvar_bucket") in {
        "risk_factor",
        "drug_response",
    } or annotation.get("impact_tier") in {"LOW", "MODERATE"}:
        bucket = "Tier 3"
    else:
        bucket = "Tier 4"

    return score, bucket, reasons


def is_carried(annotation: dict[str, Any]) -> bool:
    """False only when the genotype says so. A VCF without genotypes is taken as carried."""
    return annotation.get("zygosity") not in ("not_carried", "no_call")


def is_clinically_relevant(annotation: dict[str, Any]) -> bool:
    """Carried, pathogenic in ClinVar without benign or conflicting entries, and not common.

    No gnomAD record counts as "not common": most of the rarest pathogenic alleles have none.
    """
    gnomad_af = to_float(annotation.get("gnomad_af"))
    return (
        is_carried(annotation)
        and classify_clinvar_bucket(annotation.get("clinvar_significance", "")) == "pathogenic_or_likely_pathogenic"
        and (gnomad_af is None or gnomad_af < RARE_AF)
    )


def normalize_annotation(
    record: dict[str, Any], entry: dict[str, Any]
) -> dict[str, Any]:
    best = choose_best_annotation(entry)
    _, _, minimal_alt = minimal_alleles(int(record["pos"]), str(record["ref"]), str(record["alt"]))
    allele = minimal_alt or "-"
    clinvar = extract_clinvar_fields(entry, allele)
    freqs = extract_frequency_fields(entry, allele)
    all_consequences = collect_consequences(entry)
    clinvar_bucket = classify_clinvar_bucket(clinvar["clinvar_significance"])
    picked_impact_tier = impact_tier(best["impact"])
    picked_severity_rank = consequence_rank(best["consequence"])
    existing_variation = join_unique(
        [
            str(v)
            for v in ensure_list(entry.get("id")) + ensure_list(entry.get("input"))
            if v
        ]
    )

    annotation = {
        "input_id": record["input_id"],
        "chrom": record["chrom"],
        "pos": record["pos"],
        "ref": record["ref"],
        "alt": record["alt"],
        "genotype": record.get("genotype", "."),
        "zygosity": record.get("zygosity", ""),
        "filter": failed_filters(record),
        "gene": best["gene"],
        "gene_id": best["gene_id"],
        "feature_type": best["feature_type"],
        "feature_id": best["feature_id"],
        "consequence": best["consequence"],
        "all_consequences": join_unique(all_consequences),
        "impact": best["impact"],
        "impact_tier": picked_impact_tier,
        "consequence_severity_rank": picked_severity_rank,
        "hgvsc": best["hgvsc"],
        "hgvsp": best["hgvsp"],
        "clinvar_significance": clinvar["clinvar_significance"],
        "clinvar_bucket": clinvar_bucket,
        "clinvar_accessions": clinvar["clinvar_accessions"],
        "is_rare": False,
        "gnomad_af": freqs["gnomad_af"],
        "global_af": freqs["global_af"],
        "max_af": freqs["max_af"],
        "min_af": freqs["min_af"],
        "highest_frequency_population": freqs["highest_frequency_population"],
        "population_frequency_spread": freqs["population_frequency_spread"],
        "population_freq_summary": freqs["population_freq_summary"],
        "population_outlier_flag": freqs["population_outlier_flag"],
        "variant_class": entry.get("variant_class", ""),
        "existing_variation": existing_variation,
        "priority_score": 0,
        "priority_bucket": "Tier 4",
        "review_reasons": "",
        "clinically_relevant": False,
        "vep_status": "ok",
        "warning": join_unique([str(w) for w in ensure_list(entry.get("warnings"))] + [clinvar["warning"]]),
    }
    annotation["is_rare"] = is_rare_variant(annotation["gnomad_af"])
    annotation["clinically_relevant"] = is_clinically_relevant(annotation)
    priority_score, priority_bucket, reasons = compute_priority(annotation)
    annotation["priority_score"] = priority_score
    annotation["priority_bucket"] = priority_bucket
    annotation["review_reasons"] = join_unique(reasons)
    return annotation


def failed_filters(record: dict[str, Any]) -> str:
    return ";".join(f for f in record.get("filter") or [] if f not in ("PASS", "."))


def _query_batch(
    batch: list[dict[str, Any]], client: Any, assembly: str
) -> tuple[dict[tuple[str, ...], dict[str, Any]], dict[tuple[str, ...], str]]:
    """Return ({key: VEP entry}, {key: error}) for one batch.

    VEP answers HTTP 400 for the whole request when one variant is malformed, so a
    refused batch is halved until the bad variant is alone.
    """
    strings = [build_vep_variant_string(record) for record in batch]
    try:
        response = client.annotate_batch(strings, assembly=assembly)
    except Exception as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status == 400 and len(batch) > 1:
            middle = len(batch) // 2
            found, errors = _query_batch(batch[:middle], client, assembly)
            more_found, more_errors = _query_batch(batch[middle:], client, assembly)
            return {**found, **more_found}, {**errors, **more_errors}
        return {}, {vep_input_key(s): str(exc) for s in strings}
    # VEP can leave variants out, so match by input and never by position in the list.
    return {vep_input_key(str(e["input"])): e for e in response if isinstance(e, dict) and e.get("input")}, {}


def annotate_variants(
    records: list[dict[str, Any]],
    client: VEPClient,
    assembly: str = DEFAULT_ASSEMBLY,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    annotations: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    batch_count = 0
    failed_batches = 0

    def fail(record: dict[str, Any], status: str, message: str) -> None:
        failures.append({key: record[key] for key in ("input_id", "chrom", "pos", "ref", "alt")} | {"error": message})
        annotations.append(placeholder_annotation(record, status, message))

    queryable = []
    for record in records:
        if is_sequence_allele(record):
            queryable.append(record)
        else:
            fail(record, "skipped", "symbolic, breakend or spanning-deletion allele; not annotated by this skill")

    for batch in batch_variants(queryable, batch_size=batch_size):
        batch_count += 1
        found, errors = _query_batch(batch, client, assembly)
        failed_batches += bool(errors)
        for record in batch:
            key = vep_input_key(build_vep_variant_string(record))
            if key in errors:
                fail(record, "error", errors[key])
            elif key in found:
                annotations.append(normalize_annotation(record, found[key]))
            else:
                fail(record, "missing", "VEP response did not include an annotation for this variant")

    metadata = {
        "assembly": assembly,
        "batch_size": batch_size,
        "batches_sent": batch_count,
        "failed_batches": failed_batches,
        "source": "saved VEP result" if isinstance(client, SavedVEPClient) else "Ensembl VEP REST",
    }
    return annotations, failures, metadata


def placeholder_annotation(
    record: dict[str, Any], status: str, warning: str
) -> dict[str, Any]:
    return {
        "input_id": record["input_id"],
        "chrom": record["chrom"],
        "pos": record["pos"],
        "ref": record["ref"],
        "alt": record["alt"],
        "genotype": record.get("genotype", "."),
        "zygosity": record.get("zygosity", ""),
        "filter": failed_filters(record),
        "gene": "",
        "gene_id": "",
        "feature_type": "",
        "feature_id": "",
        "consequence": "",
        "all_consequences": "",
        "impact": "",
        "impact_tier": "UNKNOWN",
        "consequence_severity_rank": "",
        "hgvsc": "",
        "hgvsp": "",
        "clinvar_significance": "",
        "clinvar_bucket": "other_or_uncertain",
        "clinvar_accessions": "",
        "is_rare": False,
        "gnomad_af": "",
        "global_af": "",
        "max_af": "",
        "min_af": "",
        "highest_frequency_population": "",
        "population_frequency_spread": "",
        "population_freq_summary": "",
        "population_outlier_flag": False,
        "variant_class": "",
        "existing_variation": "",
        "priority_score": 0,
        "priority_bucket": "Not annotated",
        "review_reasons": "",
        "clinically_relevant": False,
        "vep_status": status,
        "warning": warning,
    }


def write_tsv(output_dir: Path, annotations: list[dict[str, Any]]) -> Path:
    tables_dir = output_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)
    output_path = tables_dir / "annotated_variants.tsv"

    with output_path.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=ANNOTATED_COLUMNS, delimiter="\t", extrasaction="ignore"
        )
        writer.writeheader()
        for row in annotations:
            writer.writerow(
                {key: render_scalar(row.get(key)) for key in ANNOTATED_COLUMNS}
            )

    return output_path


def render_scalar(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def summarize_annotations(annotations: list[dict[str, Any]]) -> dict[str, Any]:
    clinically_relevant = [row for row in annotations if row.get("clinically_relevant")]
    annotated_ok = [row for row in annotations if row.get("vep_status") == "ok"]
    annotated_missing = [
        row for row in annotations if row.get("vep_status") == "missing"
    ]
    annotated_error = [row for row in annotations if row.get("vep_status") == "error"]

    def safe_priority_score(row: dict[str, Any]) -> float:
        score = to_float(row.get("priority_score"))
        return score if score is not None else 0.0

    top_variants = sorted(
        annotations,
        key=lambda row: (
            -safe_priority_score(row),
            consequence_rank(str(row.get("consequence", ""))),
            str(row.get("input_id", "")),
        ),
    )
    top_variants = [row for row in top_variants if row.get("vep_status") == "ok" and is_carried(row)]
    pathogenic = [
        row
        for row in annotations
        if row.get("clinvar_bucket") == "pathogenic_or_likely_pathogenic" and is_carried(row)
    ]
    not_carried = [row for row in annotations if not is_carried(row)]
    annotated_skipped = [row for row in annotations if row.get("vep_status") == "skipped"]
    genes = Counter(row["gene"] for row in annotations if row.get("gene"))
    consequences = Counter(
        row["consequence"] for row in annotations if row.get("consequence")
    )
    impact_counts = Counter(
        row["impact_tier"] for row in annotations if row.get("impact_tier")
    )
    clinvar_counts = Counter(
        row["clinvar_bucket"] for row in annotations if row.get("clinvar_bucket")
    )
    tier_counts = Counter(
        row["priority_bucket"] for row in annotations if row.get("priority_bucket")
    )
    population_outliers = [
        row for row in annotations if row.get("population_outlier_flag")
    ]
    notable_non_flagged = [
        row
        for row in top_variants
        if not row.get("clinically_relevant")
        and row.get("vep_status") == "ok"
        and row.get("priority_bucket") in {"Tier 1", "Tier 2", "Tier 3"}
    ]
    warnings = [row for row in annotations if row.get("warning")]

    return {
        "clinically_relevant": clinically_relevant,
        "top_variants": top_variants[:10],
        "pathogenic": pathogenic,
        "genes": genes,
        "consequences": consequences,
        "impact_counts": impact_counts,
        "clinvar_counts": clinvar_counts,
        "tier_counts": tier_counts,
        "population_outliers": population_outliers,
        "annotated_ok": annotated_ok,
        "annotated_missing": annotated_missing,
        "annotated_error": annotated_error,
        "annotated_skipped": annotated_skipped,
        "not_carried": not_carried,
        "notable_non_flagged": notable_non_flagged[:5],
        "warnings": warnings,
    }


def format_af(value: Any) -> str:
    numeric = to_float(value)
    if numeric is None:
        return "NA"
    return f"{numeric:.6g}"


def format_reason_label(reason: str) -> str:
    mapping = {
        "rare_pathogenic_clinvar": "rare pathogenic ClinVar hit",
        "pathogenic_clinvar_no_gnomad_record": "pathogenic in ClinVar, no gnomAD record",
        "pathogenic_clinvar_not_rare": "pathogenic in ClinVar, but not rare",
        "failed_filter": "failed the VCF FILTER",
        "not_carried": "genotype does not contain this allele",
        "no_call": "genotype not called",
        "high_impact": "high predicted impact",
        "moderate_impact": "moderate predicted impact",
        "population_frequency_outlier": "population frequency outlier",
        "risk_factor": "ClinVar risk factor",
        "drug_response": "ClinVar drug response",
        "conflicting": "conflicting ClinVar evidence",
    }
    return mapping.get(reason, reason.replace("_", " "))


def format_review_reasons(value: Any) -> str:
    reasons = [
        format_reason_label(reason) for reason in str(value or "").split(";") if reason
    ]
    return ", ".join(reasons) if reasons else "No specific prioritization note"


def summarize_population_context(row: dict[str, Any]) -> str:
    highest_population = row.get("highest_frequency_population") or "NA"
    highest_af = format_af(row.get("max_af"))
    min_af = format_af(row.get("min_af"))
    spread = format_af(row.get("population_frequency_spread"))
    return (
        f"highest {highest_population}={highest_af}; min AF {min_af}; spread {spread}"
    )


def explain_non_flagged_reason(row: dict[str, Any]) -> str:
    if row.get("clinically_relevant"):
        return "Flagged as clinically relevant"
    if row.get("vep_status") != "ok":
        return f"Annotation status: {row.get('vep_status') or 'unknown'}"
    if not is_carried(row):
        return "Not flagged because the genotype does not contain this allele, or was not called"
    bucket = classify_clinvar_bucket(str(row.get("clinvar_significance", "")))
    if bucket == "conflicting":
        return "Not flagged because ClinVar entries conflict"
    if bucket != "pathogenic_or_likely_pathogenic":
        return "Not flagged because ClinVar does not include a pathogenic label"
    return f"Not flagged because gnomAD AF {format_af(row.get('gnomad_af'))} is not below the {RARE_AF} cutoff. It is still pathogenic in ClinVar"


def plot_summary_figure(summary: dict[str, Any], output_dir: Path) -> Path | None:
    """Generate a four-panel summary figure when matplotlib is available."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    figures_dir = output_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    figure_path = figures_dir / "variant_annotation_summary.png"

    tier_counts = summary["tier_counts"]
    impact_counts = summary["impact_counts"]
    clinvar_counts = summary["clinvar_counts"]
    top_variants = summary["top_variants"][:5]
    clinically_relevant = summary["clinically_relevant"]
    annotated_ok = summary["annotated_ok"]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.patch.set_facecolor("white")

    tier_order = ["Tier 1", "Tier 2", "Tier 3", "Tier 4"]
    tier_values = [tier_counts.get(label, 0) for label in tier_order]
    tier_colors = ["#b91c1c", "#ea580c", "#2563eb", "#94a3b8"]
    axes[0, 0].bar(tier_order, tier_values, color=tier_colors, edgecolor="white")
    axes[0, 0].set_title("Priority Buckets")
    axes[0, 0].set_ylabel("Variant count")
    axes[0, 0].grid(axis="y", alpha=0.25)

    impact_order = ["HIGH", "MODERATE", "LOW", "MODIFIER", "UNKNOWN"]
    impact_values = [impact_counts.get(label, 0) for label in impact_order]
    impact_colors = ["#991b1b", "#f97316", "#facc15", "#60a5fa", "#cbd5e1"]
    axes[0, 1].bar(impact_order, impact_values, color=impact_colors, edgecolor="white")
    axes[0, 1].set_title("Impact Tiers")
    axes[0, 1].set_ylabel("Variant count")
    axes[0, 1].tick_params(axis="x", rotation=20)
    axes[0, 1].grid(axis="y", alpha=0.25)

    clinvar_order = [
        "pathogenic_or_likely_pathogenic",
        "conflicting",
        "risk_factor",
        "drug_response",
        "other_or_uncertain",
        "benign_or_likely_benign",
    ]
    clinvar_values = [clinvar_counts.get(label, 0) for label in clinvar_order]
    clinvar_labels = [
        "Path/LPath",
        "Conflicting",
        "Risk",
        "Drug",
        "Uncertain",
        "Benign",
    ]
    clinvar_colors = ["#b91c1c", "#7c3aed", "#c2410c", "#0f766e", "#64748b", "#2563eb"]
    axes[1, 0].barh(
        clinvar_labels, clinvar_values, color=clinvar_colors, edgecolor="white"
    )
    axes[1, 0].set_title("ClinVar Summary")
    axes[1, 0].set_xlabel("Variant count")
    axes[1, 0].invert_yaxis()
    axes[1, 0].grid(axis="x", alpha=0.25)

    top_scores = [to_float(row.get("priority_score")) or 0.0 for row in top_variants]
    top_labels = [
        f"{row['input_id']} | {row.get('gene') or 'NA'}" for row in top_variants
    ]
    bucket_colors = {
        "Tier 1": "#b91c1c",
        "Tier 2": "#ea580c",
        "Tier 3": "#2563eb",
        "Tier 4": "#94a3b8",
    }
    top_colors = [
        bucket_colors.get(row.get("priority_bucket"), "#94a3b8") for row in top_variants
    ]
    axes[1, 1].barh(top_labels, top_scores, color=top_colors, edgecolor="white")
    axes[1, 1].set_title("Top Prioritized Variants")
    axes[1, 1].set_xlabel("Priority score")
    axes[1, 1].invert_yaxis()
    axes[1, 1].grid(axis="x", alpha=0.25)
    for index, row in enumerate(top_variants):
        score = top_scores[index]
        axes[1, 1].text(
            score + max(1.0, score * 0.01),
            index,
            row.get("priority_bucket") or "NA",
            va="center",
            fontsize=8,
        )

    total_variants = (
        len(summary["annotated_ok"])
        + len(summary["annotated_missing"])
        + len(summary["annotated_error"])
        + len(summary["annotated_skipped"])
    )
    fig.suptitle("Variant Annotation Summary", fontsize=16, fontweight="bold")
    fig.text(
        0.99,
        0.98,
        "\n".join(
            [
                f"Parsed: {total_variants}",
                f"Annotated: {len(annotated_ok)}",
                f"Clinically relevant: {len(clinically_relevant)}",
                f"Top score: {int(max(top_scores)) if top_scores else 0}",
            ]
        ),
        ha="right",
        va="top",
        fontsize=9,
        bbox={
            "boxstyle": "round,pad=0.4",
            "facecolor": "#f8fafc",
            "edgecolor": "#cbd5e1",
        },
    )
    fig.tight_layout(rect=(0, 0, 0.98, 0.95))
    fig.savefig(figure_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return figure_path


def generate_markdown_report(
    input_path: Path,
    output_dir: Path,
    annotations: list[dict[str, Any]],
    failures: list[dict[str, Any]],
    metadata: dict[str, Any],
    tsv_path: Path,
    figure_path: Path | None = None,
) -> str:
    summary = summarize_annotations(annotations)
    clinically_relevant = summary["clinically_relevant"]
    pathogenic = summary["pathogenic"]
    genes = summary["genes"]
    consequences = summary["consequences"]
    impact_counts = summary["impact_counts"]
    clinvar_counts = summary["clinvar_counts"]
    tier_counts = summary["tier_counts"]
    population_outliers = summary["population_outliers"]
    top_variants = summary["top_variants"]
    annotated_ok = summary["annotated_ok"]
    annotated_missing = summary["annotated_missing"]
    annotated_error = summary["annotated_error"]
    notable_non_flagged = summary["notable_non_flagged"]
    warnings = summary["warnings"]
    annotated_skipped = summary["annotated_skipped"]
    not_carried = summary["not_carried"]
    unannotated = annotated_missing + annotated_error + annotated_skipped
    common_pathogenic = [row for row in pathogenic if not row.get("clinically_relevant")]

    header = generate_report_header(
        title="Variant Annotation Report",
        skill_name=SKILL_NAME,
        skill_version=SKILL_VERSION,
        input_files=[input_path],
        extra_metadata={
            "Assembly": metadata["assembly"],
            "Annotation source": metadata.get("source", "Ensembl VEP REST"),
            "Batches": str(metadata["batches_sent"]),
            "Output": str(output_dir),
        },
    )

    first: list[str] = []
    if unannotated:
        first.append(f"- **Incomplete: {len(unannotated)} of {len(annotations)} variants have no annotation.** "
                     "They may include important ones. They are listed under Not Annotated.")
    if metadata.get("assembly_note"):
        first.append(f"- {metadata['assembly_note']}")
    if common_pathogenic:
        names = ", ".join(f"{row.get('gene') or 'NA'} {row['input_id']}" for row in common_pathogenic)
        first.append(f"- ClinVar calls these pathogenic, but they are too common to be flagged by the rarity rule: {names}. "
                     "They can still matter, above all with two copies.")
    if not_carried:
        first.append(f"- {len(not_carried)} allele(s) in the file are not carried by the first sample, or were not called. They are not ranked.")
    if not any(row.get("zygosity") for row in annotations) and annotations:
        first.append("- The file has no genotypes, so every listed allele is treated as carried.")

    lines = (["## Read This First", "", *first, ""] if first else []) + [
        "## Overview",
        "",
        f"- Variants parsed: {len(annotations)}",
        f"- Variants annotated successfully: {len(annotated_ok)}",
        f"- Clinically relevant findings: {len(clinically_relevant)}",
        f"- Pathogenic / likely pathogenic ClinVar calls: {len(pathogenic)}",
        f"- Population-frequency outliers: {len(population_outliers)}",
        f"- Failed variant batches: {metadata['failed_batches']}",
        f"- Annotated TSV: `{tsv_path.relative_to(output_dir)}`",
        "",
        "## Executive Summary",
        "",
    ]

    if clinically_relevant:
        lines.append(
            f"- {len(clinically_relevant)} variants met the clinical relevance rule: carried, pathogenic / likely pathogenic in ClinVar, and gnomAD AF below 0.001 or no gnomAD record."
        )
    else:
        lines.append(
            "- No annotated variant met the clinical relevance rule: carried, pathogenic / likely pathogenic in ClinVar, and gnomAD AF below 0.001 or no gnomAD record. This does not show that the person has no disease-causing variant."
        )

    if pathogenic:
        lines.append(
            f"- {len(pathogenic)} carried variants are pathogenic or likely pathogenic in ClinVar; {len(common_pathogenic)} of them are too common for the rule above."
        )
    else:
        lines.append(
            "- No variants carried pathogenic or likely pathogenic ClinVar labels."
        )

    if top_variants:
        top = top_variants[0]
        lines.append(
            f"- Top-ranked variant: `{top['input_id']}` in `{top.get('gene') or 'NA'}` ({top.get('priority_bucket') or 'NA'}, score {top.get('priority_score') or 0}) driven by {format_review_reasons(top.get('review_reasons'))}."
        )

    if population_outliers:
        lines.append(
            f"- {len(population_outliers)} variants showed notable frequency spread across populations; review these carefully before treating rarity as globally representative."
        )

    if unannotated or warnings:
        lines.append(
            f"- Data quality note: {len(annotated_missing)} variants were missing VEP output, {len(annotated_error)} had request-level errors, and {len(warnings)} carried VEP warnings."
        )
    else:
        lines.append(
            "- Data quality note: all parsed variants returned without request-level errors or VEP warnings."
        )

    lines.extend(
        [
            "",
            "## Data Quality / Coverage",
            "",
            f"- VEP status `ok`: {len(annotated_ok)}",
            f"- VEP status `missing`: {len(annotated_missing)}",
            f"- VEP status `error`: {len(annotated_error)}",
            f"- VEP status `skipped`: {len(annotated_skipped)}",
            f"- Variants with warning metadata: {len(warnings)}",
            "",
            "## Top Prioritized Variants",
            "",
        ]
    )

    if top_variants:
        lines.extend(
            [
                "| Variant | Gene | Genotype | Change | Priority | Rationale |",
                "|---|---|---|---|---|---|",
            ]
        )
        for row in top_variants[:5]:
            change = (
                row.get("hgvsp") or row.get("hgvsc") or row.get("consequence") or "NA"
            )
            lines.append(
                f"| {row['input_id']} | {row.get('gene') or 'NA'} | {row.get('genotype') or 'NA'} | {change} | "
                f"{row.get('priority_bucket') or 'NA'} ({row.get('priority_score') or 0}) | {format_review_reasons(row.get('review_reasons'))} |"
            )
    else:
        lines.append("No prioritized variants were available.")

    lines.extend(
        [
            "",
            "## Clinically Relevant Findings",
            "",
        ]
    )

    if clinically_relevant:
        lines.extend(
            [
                "| Variant | Gene | Genotype | Change | ClinVar | Evidence |",
                "|---|---|---|---|---|---|",
            ]
        )
        for row in clinically_relevant:
            variant_label = f"{row['input_id']} ({row['chrom']}:{row['pos']} {row['ref']}>{row['alt']})"
            change = (
                row.get("hgvsp") or row.get("hgvsc") or row.get("consequence") or "NA"
            )
            lines.append(
                f"| {variant_label} | {row.get('gene') or 'NA'} | {row.get('genotype') or 'NA'} | {change} | "
                f"{row.get('clinvar_significance') or 'NA'} | gnomAD AF {format_af(row.get('gnomad_af'))}; {format_review_reasons(row.get('review_reasons'))} |"
            )
    else:
        lines.append(
            "No annotated variant met the ClinVar pathogenicity and rarity filter."
        )

    lines.extend(
        [
            "",
            "## Notable Non-Flagged Variants",
            "",
        ]
    )
    if notable_non_flagged:
        lines.extend(
            [
                "| Variant | Gene | Priority | Why it was not flagged |",
                "|---|---|---|---|",
            ]
        )
        for row in notable_non_flagged:
            lines.append(
                f"| {row['input_id']} | {row.get('gene') or 'NA'} | {row.get('priority_bucket') or 'NA'} ({row.get('priority_score') or 0}) | {explain_non_flagged_reason(row)} |"
            )
    else:
        lines.append(
            "No additional high-priority non-flagged variants stood out in this run."
        )

    if unannotated:
        lines.extend(["", "## Not Annotated", "", "| Variant | Status | Why |", "|---|---|---|"])
        for row in unannotated[:50]:
            lines.append(f"| {row['chrom']}:{row['pos']} {row['ref']}>{row['alt']} ({row['input_id']}) | {row['vep_status']} | {row['warning']} |")
        if len(unannotated) > 50:
            lines.append(f"\n{len(unannotated) - 50} more are in `tables/annotated_variants.tsv`.")

    lines.extend(
        [
            "",
            "## Annotation Summary",
            "",
            "### Priority Buckets",
            "",
        ]
    )
    if tier_counts:
        for bucket, count in sorted(tier_counts.items()):
            lines.append(f"- {bucket}: {count}")
    else:
        lines.append("- No priority buckets were assigned.")

    lines.extend(
        [
            "",
            "### Impact Tiers",
            "",
        ]
    )
    if impact_counts:
        for tier in ("HIGH", "MODERATE", "LOW", "MODIFIER", "UNKNOWN"):
            if tier in impact_counts:
                lines.append(f"- {tier}: {impact_counts[tier]}")
    else:
        lines.append("- No impact tiers were returned.")

    lines.extend(
        [
            "",
            "### ClinVar Summary",
            "",
        ]
    )
    if clinvar_counts:
        for bucket, count in clinvar_counts.most_common():
            lines.append(f"- {bucket}: {count}")
    else:
        lines.append("- No ClinVar categories were returned.")

    lines.extend(
        [
            "",
            "### Most Frequent Consequences",
            "",
        ]
    )
    if consequences:
        for consequence, count in consequences.most_common(10):
            lines.append(f"- {consequence}: {count}")
    else:
        lines.append("- No consequence annotations were returned.")

    lines.extend(
        [
            "",
            "### Genes Hit",
            "",
        ]
    )
    if genes:
        for gene, count in genes.most_common(10):
            lines.append(f"- {gene}: {count}")
    else:
        lines.append("- No gene-level annotations were returned.")

    lines.extend(
        [
            "",
            "### Population Frequency Context",
            "",
        ]
    )
    if population_outliers:
        for row in population_outliers[:5]:
            lines.append(f"- {row['input_id']}: {summarize_population_context(row)}")
    else:
        lines.append("- No strong population-frequency outliers were detected.")

    lines.extend(
        [
            "",
            "## Interpretation Caveats",
            "",
            "- `Clinically relevant` is a narrow reporting rule in this skill, not a clinical diagnosis or ACMG-style classification.",
            "- ClinVar strings may contain mixed or conflicting labels; review the underlying accessions before acting on a summary bucket.",
            "- Population rarity depends on dataset coverage and ancestry context, so frequency outliers should be interpreted with care.",
            "- ClinVar terms come from VEP without review stars, so a single old submission counts the same as an expert panel. Check the stars on ClinVar.",
            "- The consequence shown is the most severe across transcripts, which may not be the main (MANE Select) transcript.",
        ]
    )

    if figure_path is not None:
        lines.extend(
            [
                "",
                "## Summary Figure",
                "",
                f"- Summary figure: `figures/{figure_path.name}`",
                "- The figure is supplementary; the text tables above remain the primary machine-readable summary.",
            ]
        )

    lines.extend(
        [
            "",
            "## Methods",
            "",
            "- Parsed the VCF with `pysam.VariantFile`.",
            f"- Annotation source: {metadata.get('source', 'Ensembl VEP REST')}, {metadata['assembly']}, batches of {metadata['batch_size']}.",
            "- Matched each VEP result, ClinVar term and gnomAD frequency to the exact allele.",
            "- Prioritized the most severe consequence per variant across transcript and other feature annotations.",
            "- Normalized ClinVar labels into buckets and extracted population-aware frequency context where available.",
            "- Assigned a numeric priority score plus a human-readable tier to rank variants for reporting.",
            "- gnomAD AF is the higher of the exome and genome overall frequencies.",
            "",
            "## Notes",
            "",
        ]
    )
    if failures:
        note_bits: list[str] = []
        if annotated_missing:
            note_bits.append(f"{len(annotated_missing)} missing VEP annotations")
        if annotated_error:
            note_bits.append(f"{len(annotated_error)} request-level errors")
        if annotated_skipped:
            note_bits.append(f"{len(annotated_skipped)} alleles this skill cannot annotate")
        failure_note = (
            ", ".join(note_bits) if note_bits else f"{len(failures)} failed annotations"
        )
        lines.append(f"- Observed {failure_note}; see `result.json` for details.")
    else:
        lines.append("- All variant batches completed without request-level errors.")
    if warnings:
        lines.append(
            f"- {len(warnings)} variants carried VEP warning metadata; review `result.json` if any prioritized calls seem incomplete."
        )

    return header + "\n".join(lines) + generate_report_footer()


def parse_input(input_path: Path) -> list[dict[str, Any]]:
    """Read and validate the input VCF."""
    return parse_vcf(input_path)


def analyse(
    records: list[dict[str, Any]],
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Run the core variant annotation workflow."""
    saved = getattr(args, "vep_json", None) or (DEMO_VEP_JSON if args.demo else None)
    client = SavedVEPClient(saved, args.assembly) if saved else VEPClient(cache_dir=args.cache_dir, use_cache=not args.no_cache)
    return annotate_variants(
        records,
        client=client,
        assembly=args.assembly,
        batch_size=args.batch_size,
    )


def generate_report(
    input_path: Path,
    output_dir: Path,
    annotations: list[dict[str, Any]],
    failures: list[dict[str, Any]],
    metadata: dict[str, Any],
    tsv_path: Path,
    figure_path: Path | None = None,
) -> Path:
    """Write the markdown report and return its path."""
    report_text = generate_markdown_report(
        input_path=input_path,
        output_dir=output_dir,
        annotations=annotations,
        failures=failures,
        metadata=metadata,
        tsv_path=tsv_path,
        figure_path=figure_path,
    )
    report_path = output_dir / "report.md"
    report_path.write_text(report_text)
    return report_path


def write_reproducibility_bundle(
    output_dir: Path,
    args: argparse.Namespace,
    input_path: Path,
) -> Path:
    """Write reproducibility/commands.sh and environment.yml with the shared helpers.

    checksums.sha256 is written separately by write_bundle_checksums, after every
    output exists. A copy of commands.sh also goes to <output>/commands.sh, which
    result.json lists as `root_commands`.
    """
    from clawbio.common.reproducibility import (
        ReproCommand,
        ReproPath,
        write_environment_yml,
        write_portable_commands_sh,
    )

    out = Path(output_dir).resolve()
    run_args: list = ["--demo"] if args.demo else [
        "--input", ReproPath(Path(input_path).resolve(), anchor="repo_root")
    ]
    run_args += ["--output", ReproPath(out, anchor="output_dir")]
    run_args += ["--assembly", args.assembly, "--batch-size", str(args.batch_size)]
    if getattr(args, "vep_json", None):
        run_args += ["--vep-json", ReproPath(Path(args.vep_json).resolve())]
    if args.no_cache:
        run_args.append("--no-cache")
    elif args.cache_dir and Path(args.cache_dir) != DEFAULT_CACHE_DIR:
        # The default lives in the home folder; it is the default on replay too.
        run_args += ["--cache-dir", ReproPath(Path(args.cache_dir).resolve())]

    commands_path = write_portable_commands_sh(
        out,
        ReproCommand(
            script_path=Path(__file__).resolve().relative_to(_PROJECT_ROOT),
            args=run_args,
            comment="Reproduce this variant-annotation run",
        ),
        repo_root=_PROJECT_ROOT,
    )
    write_environment_yml(
        out,
        env_name="clawbio-variant-annotation",
        pip_deps=["pysam>=0.22", "requests", "matplotlib"],
    )
    (out / "commands.sh").write_text(commands_path.read_text())
    return commands_path


def write_bundle_checksums(output_dir: Path, outputs: list[Path]) -> Path:
    """Write reproducibility/checksums.sha256 last, over this run's outputs only."""
    from clawbio.common.reproducibility import write_checksums

    out = Path(output_dir).resolve()
    return write_checksums([Path(p).resolve() for p in outputs], out, anchor=out)


def run_pipeline(args: argparse.Namespace) -> dict[str, Any]:
    input_path = DEFAULT_DEMO_INPUT if args.demo else Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Input VCF not found: {input_path}")

    output_dir = Path(args.output)
    if output_dir.exists() and any(output_dir.iterdir()):
        print(
            f"Warning: output directory already exists and contains files: {output_dir}"
        )

    print(f"Parsing VCF with pysam: {input_path}")
    try:
        records = parse_input(input_path)
        found_assembly = assembly_from_header(read_vcf_header(input_path))
    except (OSError, NotImplementedError) as exc:
        raise ValueError(f"{input_path.name} could not be read as a VCF: {exc}") from None
    print(f"  Parsed {len(records)} variant records")
    if not records:
        raise ValueError(f"{input_path.name} contains no variants, so there is nothing to report")
    if found_assembly and found_assembly != args.assembly:
        raise ValueError(
            f"{input_path.name} says it is {found_assembly}, but --assembly is {args.assembly}. "
            f"The same position is a different place in the other build. Re-run with --assembly {found_assembly}."
        )

    print("Annotating variants via Ensembl VEP...")
    annotations, failures, metadata = analyse(records, args)
    if not any(row.get("vep_status") == "ok" for row in annotations):
        reason = failures[0]["error"] if failures else "no answer"
        raise RuntimeError(f"no variant could be annotated, so no report was written. First error: {reason}")
    if not found_assembly:
        metadata["assembly_note"] = (
            f"The VCF header does not name its genome build. {args.assembly} was assumed; if that is wrong, every result here is wrong."
        )
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Writing annotated TSV...")
    tsv_path = write_tsv(output_dir, annotations)

    print("Writing summary figure...")
    summary_data = summarize_annotations(annotations)
    figure_path = plot_summary_figure(summary_data, output_dir)

    print("Writing markdown report...")
    report_path = generate_report(
        input_path=input_path,
        output_dir=output_dir,
        annotations=annotations,
        failures=failures,
        metadata=metadata,
        tsv_path=tsv_path,
        figure_path=figure_path,
    )

    commands_path = output_dir / "reproducibility" / "commands.sh"

    clinically_relevant = summary_data["clinically_relevant"]
    pathogenic = summary_data["pathogenic"]
    genes = sorted({row["gene"] for row in annotations if row.get("gene")})
    top_variants = summary_data["top_variants"]
    impact_counts = summary_data["impact_counts"]
    tier_counts = summary_data["tier_counts"]
    clinvar_counts = summary_data["clinvar_counts"]
    input_checksum = sha256_file(input_path)

    print("Writing result.json...")
    write_result_json(
        output_dir=output_dir,
        skill=SKILL_NAME,
        version=SKILL_VERSION,
        input_checksum=input_checksum,
        summary={
            "variants_in_vcf": len(records),
            "variants_annotated": len(summary_data["annotated_ok"]),
            "variants_not_annotated": len(annotations) - len(summary_data["annotated_ok"]),
            "variants_not_carried": len(summary_data["not_carried"]),
            "batches_sent": metadata["batches_sent"],
            "failed_batches": metadata["failed_batches"],
            "clinically_relevant_findings": len(clinically_relevant),
            "tier_1_variants": tier_counts.get("Tier 1", 0),
            "high_impact_variants": impact_counts.get("HIGH", 0),
            "pathogenic_or_likely_pathogenic": len(pathogenic),
            "genes_hit": len(genes),
            "assembly": metadata["assembly"],
        },
        data={
            "annotations": annotations,
            "top_variants": top_variants,
            "flagged_findings": clinically_relevant,
            "summary_tables": {
                "priority_buckets": dict(tier_counts),
                "impact_tiers": dict(impact_counts),
                "clinvar_buckets": dict(clinvar_counts),
            },
            "failed_variants": failures,
            "api_metadata": metadata,
            "files": {
                "report": str(report_path.name),
                "annotated_tsv": str(tsv_path.relative_to(output_dir)),
                "commands": str(commands_path.relative_to(output_dir)),
                "root_commands": "commands.sh",
                "summary_figure": str(figure_path.relative_to(output_dir))
                if figure_path
                else "",
            },
            "disclaimer": DISCLAIMER,
        },
    )

    print("Writing reproducibility bundle...")
    write_reproducibility_bundle(output_dir, args, input_path)
    write_bundle_checksums(
        output_dir,
        [report_path, tsv_path, output_dir / "result.json"] + ([figure_path] if figure_path else []),
    )

    return {
        "input_path": str(input_path),
        "output_dir": str(output_dir),
        "report_path": str(report_path),
        "annotated_tsv": str(tsv_path),
        "variants": len(annotations),
        "clinically_relevant": len(clinically_relevant),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Annotate VCF variants with Ensembl VEP and summarize clinically relevant findings."
    )
    parser.add_argument("--input", type=Path, help="Input VCF path (.vcf, .vcf.gz or .bcf)")
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("variant_annotation_report"),
        help="Output directory",
    )
    parser.add_argument(
        "--demo", action="store_true", help="Run the bundled demo from saved annotations, no network"
    )
    parser.add_argument(
        "--assembly",
        default=DEFAULT_ASSEMBLY,
        choices=sorted(VEP_BASE_URLS),
        help="Genome assembly to use (default: GRCh38)",
    )
    parser.add_argument(
        "--vep-json",
        type=Path,
        help="Use a saved VEP result (REST response or `vep --json` output) instead of the network",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help="Variants per VEP POST request",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_CACHE_DIR,
        help="Local cache directory for VEP responses",
    )
    parser.add_argument(
        "--no-cache", action="store_true", help="Disable local VEP response caching"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.demo and not args.input:
        print("ERROR: Provide --input <variants.vcf> or --demo", file=sys.stderr)
        sys.exit(1)
    if args.batch_size <= 0:
        print("ERROR: --batch-size must be greater than 0", file=sys.stderr)
        sys.exit(1)

    try:
        result = run_pipeline(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    print()
    print(f"Report written to {result['report_path']}")
    print(f"Annotated TSV written to {result['annotated_tsv']}")
    print(f"Clinically relevant findings: {result['clinically_relevant']}")


if __name__ == "__main__":
    main()
