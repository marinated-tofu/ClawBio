#!/usr/bin/env python3
"""
ClinPGx: Query the ClinPGx REST API for pharmacogenomic data.

Usage:
    python clinpgx.py --gene CYP2D6 --output report/
    python clinpgx.py --genes "CYP2D6,CYP2C19" --drugs "warfarin" --output report/
    python clinpgx.py --demo --output /tmp/clinpgx_demo
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shlex
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.report import Dataset, skill_version, write_result_json
from clawbio.common.reproducibility import (
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_URL = "https://api.clinpgx.org/v1"
RATE_LIMIT_INTERVAL = 0.55  # seconds between requests (stay under 2 req/sec)
CACHE_TTL = 86400  # 24 hours
USER_AGENT = f"ClawBio-ClinPGx/{skill_version(__file__)}"
# Strongest first: https://www.clinpgx.org/page/clinAnnLevels
EVIDENCE_LEVELS = ["1A", "1B", "2A", "2B", "3", "4"]
DEMO_GENE = "CYP2D6"

DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Consult a healthcare "
    "professional before making any medical decisions."
)

# ---------------------------------------------------------------------------
# API Client
# ---------------------------------------------------------------------------


class ClinPGxClient:
    """Rate-limited, caching HTTP client for the ClinPGx REST API."""

    def __init__(self, cache_dir: Path, use_cache: bool = True):
        self.cache_dir = cache_dir
        self.use_cache = use_cache
        self._last_request_time = 0.0
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        })
        if use_cache:
            try:
                cache_dir.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                print(f"  WARNING: cache folder unusable, querying the API directly ({e})")
                self.use_cache = False

    # --- Rate limiting ---

    def _throttle(self):
        elapsed = time.time() - self._last_request_time
        if elapsed < RATE_LIMIT_INTERVAL:
            time.sleep(RATE_LIMIT_INTERVAL - elapsed)
        self._last_request_time = time.time()

    # --- Caching ---

    def _cache_key(self, endpoint: str, params: dict) -> str:
        raw = f"{endpoint}|{json.dumps(params, sort_keys=True)}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _get_cached(self, key: str) -> Optional[dict]:
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text())
            if time.time() - data.get("_cached_at", 0) < CACHE_TTL:
                return data.get("response")
        except (ValueError, TypeError, AttributeError, OSError):
            pass
        return None

    def _set_cached(self, key: str, response_data):
        path = self.cache_dir / f"{key}.json"
        try:
            path.write_text(json.dumps({
                "_cached_at": time.time(),
                "response": response_data,
            }, indent=2))
        except OSError as e:
            print(f"  WARNING: could not write cache ({e})")

    # --- Core request ---

    def _request(self, endpoint: str, params: dict | None = None) -> dict:
        params = params or {}
        cache_key = self._cache_key(endpoint, params)

        if self.use_cache:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached

        self._throttle()
        url = f"{BASE_URL}/{endpoint}"
        resp = self.session.get(url, params=params, timeout=30)

        if resp.status_code == 429:
            time.sleep(2.0)
            resp = self.session.get(url, params=params, timeout=30)

        if resp.status_code == 404:
            # The API's answer when a filter matches no record; not a failure.
            data = {"data": []}
        else:
            resp.raise_for_status()
            data = resp.json()

        if self.use_cache:
            self._set_cached(cache_key, data)

        return data

    # --- Public API methods ---

    def get_gene(self, symbol: str) -> list[dict]:
        """Search gene by HGNC symbol."""
        result = self._request("data/gene", {"symbol": symbol, "view": "max"})
        return result.get("data", [])

    def search_chemical(self, name: str) -> list[dict]:
        """Search chemical/drug by name."""
        result = self._request("data/chemical", {"name": name})
        return result.get("data", [])

    def get_clinical_annotations(
        self, gene_symbol: str | None = None, chemical_name: str | None = None
    ) -> list[dict]:
        """Get clinical annotations filtered by gene and/or drug."""
        params: dict = {}
        if gene_symbol:
            params["location.genes.symbol"] = gene_symbol
        if chemical_name:
            params["relatedChemicals.name"] = chemical_name
        result = self._request("data/clinicalAnnotation", params)
        return result.get("data", [])

    def get_guidelines(
        self,
        gene_accession_id: str | None = None,
        source: str | None = None,
        chemical_name: str | None = None,
    ) -> list[dict]:
        """Get guideline annotations."""
        params: dict = {}
        if gene_accession_id:
            params["relatedGenes.accessionId"] = gene_accession_id
        if chemical_name:
            params["relatedChemicals.name"] = chemical_name
        if source:
            params["source"] = source
        result = self._request("data/guidelineAnnotation", params)
        return result.get("data", [])

    def get_drug_labels(
        self, gene_symbol: str | None = None, chemical_name: str | None = None
    ) -> list[dict]:
        """Get FDA/EMA drug labels with PGx info."""
        params: dict = {}
        if gene_symbol:
            params["relatedGenes.symbol"] = gene_symbol
        if chemical_name:
            params["relatedChemicals.name"] = chemical_name
        result = self._request("data/label", params)
        return result.get("data", [])

    def get_variant_annotations(self, gene_symbol: str) -> list[dict]:
        """Get variant annotations for a gene."""
        result = self._request(
            "data/variantAnnotation",
            {"location.genes.symbol": gene_symbol},
        )
        return result.get("data", [])


# ---------------------------------------------------------------------------
# Data extraction helpers
# ---------------------------------------------------------------------------


def normalise_symbol(text: str) -> str:
    """Upper-case a gene symbol, keeping HGNC's lower-case 'orf' (C9orf72)."""
    return re.sub(r"^(C(?:\d+|X|Y))ORF(\d+)$", r"\1orf\2", text.strip().upper())


def _names(items: list[dict] | None, key: str) -> str:
    return ", ".join(str(i[key]) for i in items or [] if i and i.get(key))


def _term(value) -> str:
    """The API sends controlled terms as {"term": ...}; accept a plain string too."""
    return str((value.get("term") if isinstance(value, dict) else value) or "")


def extract_gene_summary(gene_data: dict) -> dict:
    """Extract key fields from a gene API response."""
    return {
        "symbol": gene_data.get("symbol") or "",
        "name": gene_data.get("name") or "",
        "id": gene_data.get("id") or "",
        "chr": (gene_data.get("chr") or {}).get("name") or "",
        "cpic_gene": bool(gene_data.get("cpicGene")),
        "allele_type": gene_data.get("alleleType") or "",
    }


def extract_annotation_row(ann: dict) -> dict:
    """Extract a row from a clinical annotation.

    Real records name the gene and variant under `location` and the category under `types`;
    `relatedGenes` and `phenotypeCategory` are accepted as fallbacks.
    """
    location = ann.get("location") or {}
    return {
        "id": ann.get("accessionId") or ann.get("id") or "",
        "gene": _names(location.get("genes") or ann.get("relatedGenes"), "symbol"),
        "variant": location.get("displayName") or "",
        "drug": _names(ann.get("relatedChemicals"), "name"),
        "evidence_level": _term(ann.get("levelOfEvidence")),
        "phenotype_category": ", ".join(ann.get("types") or []) or ann.get("phenotypeCategory") or "",
    }


def extract_guideline_row(gl: dict) -> dict:
    """Extract a row from a guideline annotation."""
    return {
        "id": gl.get("id") or "",
        "name": gl.get("name") or "",
        "gene": _names(gl.get("relatedGenes"), "symbol"),
        "drug": _names(gl.get("relatedChemicals"), "name"),
        "source": gl.get("source") or "",
        "recommendation": bool(gl.get("recommendation")),
        "dosing_info": bool(gl.get("dosingInformation")),
    }


def extract_label_row(label: dict) -> dict:
    """Extract a row from a drug label."""
    return {
        "id": label.get("id") or "",
        "name": label.get("name") or "",
        "gene": _names(label.get("relatedGenes"), "symbol"),
        "drug": _names(label.get("relatedChemicals"), "name"),
        "source": label.get("source") or "",
        "testing_level": _term(label.get("testing")) or label.get("testingLevel") or "",
    }


# ---------------------------------------------------------------------------
# Query execution
# ---------------------------------------------------------------------------


SECTIONS = {
    "clinical_annotations": "Clinical annotations",
    "guidelines": "Guidelines",
    "drug_labels": "Drug labels",
}


def _evidence_rank(row: dict) -> int:
    level = row["evidence_level"]
    return EVIDENCE_LEVELS.index(level) if level in EVIDENCE_LEVELS else len(EVIDENCE_LEVELS)


def _fetch_sections(fetchers: dict) -> dict:
    """Fetch each section on its own, so one failed request does not lose the others.

    A failed section is named in `errors`: an empty list there means "none exist", not "not asked".
    """
    extract = {
        "clinical_annotations": extract_annotation_row,
        "guidelines": extract_guideline_row,
        "drug_labels": extract_label_row,
    }
    result: dict = {"errors": {}}
    for section, fetch in fetchers.items():
        print(f"  Fetching {SECTIONS[section].lower()}...")
        try:
            result[section] = [extract[section](record) for record in fetch()]
        except requests.RequestException as e:
            print(f"  ERROR: {SECTIONS[section].lower()} could not be retrieved: {e}")
            result[section] = []
            result["errors"][section] = str(e)
    result["clinical_annotations"].sort(key=_evidence_rank)
    return result


def query_gene(client: ClinPGxClient, symbol: str) -> dict:
    """Run all queries for a gene and return structured results."""
    print(f"  Querying gene: {symbol}")
    genes = client.get_gene(symbol)
    if not genes:
        print(f"  WARNING: Gene '{symbol}' not found in ClinPGx")
        return {"symbol": symbol, "found": False}

    gene = genes[0]
    return {
        "symbol": symbol,
        "found": True,
        "gene": extract_gene_summary(gene),
        **_fetch_sections({
            "clinical_annotations": lambda: client.get_clinical_annotations(gene_symbol=symbol),
            "guidelines": lambda: client.get_guidelines(gene_accession_id=gene.get("id", "")),
            "drug_labels": lambda: client.get_drug_labels(gene_symbol=symbol),
        }),
    }


def query_drug(client: ClinPGxClient, name: str) -> dict:
    """Run all queries for a drug and return structured results."""
    print(f"  Querying drug: {name}")
    chemicals = client.search_chemical(name)
    if not chemicals:
        print(f"  WARNING: Drug '{name}' not found in ClinPGx")
        return {"name": name, "found": False}

    chem = chemicals[0]
    return {
        "name": name,
        "found": True,
        "chemical": {
            "id": chem.get("id") or "",
            "name": chem.get("name") or "",
            "types": chem.get("types") or [],
        },
        **_fetch_sections({
            "clinical_annotations": lambda: client.get_clinical_annotations(chemical_name=name),
            "guidelines": lambda: client.get_guidelines(chemical_name=name),
            "drug_labels": lambda: client.get_drug_labels(chemical_name=name),
        }),
    }


def summarise(gene_results: list[dict], drug_results: list[dict]) -> dict:
    """Counts for result.json. A record that matches both a gene and a drug query counts once."""
    def unique(section: str) -> int:
        rows = [r for res in gene_results + drug_results if res.get("found") for r in res.get(section, [])]
        return len({r["id"] or json.dumps(r, sort_keys=True) for r in rows})

    return {
        "genes_queried": len(gene_results),
        "drugs_queried": len(drug_results),
        "annotations_found": unique("clinical_annotations"),
        "guidelines_found": unique("guidelines"),
        "labels_found": unique("drug_labels"),
        "failed_queries": [r.get("symbol") or r.get("name") for r in gene_results + drug_results if r.get("error")],
        "not_found": [r.get("symbol") or r.get("name") for r in gene_results + drug_results
                      if not r.get("found") and not r.get("error")],
    }


def run_status(results: list[dict]) -> str:
    """ok, partial (something could not be retrieved) or error (nothing could)."""
    if results and all(r.get("error") for r in results):
        return "error"
    return "partial" if any(r.get("error") or r.get("errors") for r in results) else "ok"


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------


FAILED_NOTE = "The database was not reached, so this says nothing about whether records exist."


def _miss_text(kind: str, name: str, result: dict) -> str:
    if result.get("error"):
        return f"{kind} {name}: LOOKUP FAILED ({result['error']}). {FAILED_NOTE}"
    return f"{kind} {name}: NOT FOUND"


def _miss_markdown(kind: str, name: str, result: dict) -> list[str]:
    if result.get("error"):
        return [f"## {kind}: {name} (lookup failed)", "", f"**{FAILED_NOTE}**", "", f"Error: `{result['error']}`", ""]
    return [f"## {kind}: {name} (not found)", ""]


def _section_warnings(result: dict) -> list[str]:
    return [f"WARNING: {SECTIONS[s].lower()} could not be retrieved, so none are listed ({e})"
            for s, e in (result.get("errors") or {}).items()]


def _count(result: dict, section: str) -> str:
    return "NOT RETRIEVED" if section in (result.get("errors") or {}) else f"{len(result.get(section, []))} found"


def generate_text_summary(gene_results: list[dict], drug_results: list[dict]) -> str:
    """Generate a concise text summary for stdout."""
    lines = ["CLINPGX REPORT", "=" * 60, ""]

    for gr in gene_results:
        if not gr.get("found"):
            lines.append(_miss_text("Gene", gr["symbol"], gr))
            lines.append("")
            continue
        g = gr["gene"]
        lines.append(f"== GENE: {g['symbol']} ==")
        lines.append(f"Name: {g['name']}")
        lines.append(f"ClinPGx ID: {g['id']}")
        lines.append(f"Chromosome: {g['chr']}")
        lines.append(f"CPIC Gene: {'Yes' if g['cpic_gene'] else 'No'}")
        lines.extend(_section_warnings(gr))
        lines.append("")

        anns = gr["clinical_annotations"]
        lines.append(f"Clinical Annotations: {_count(gr, 'clinical_annotations')}")
        if anns:
            lines.append(f"  {'Drug':<30s} {'Evidence':<12s} {'Category'}")
            lines.append(f"  {'-'*30} {'-'*12} {'-'*20}")
            seen = set()
            for a in anns[:20]:
                key = (a["drug"], a["evidence_level"])
                if key in seen:
                    continue
                seen.add(key)
                lines.append(
                    f"  {a['drug']:<30s} {a['evidence_level']:<12s} {a['phenotype_category']}"
                )
            if len(anns) > 20:
                lines.append(f"  ... and {len(anns) - 20} more")
        lines.append("")

        gls = gr["guidelines"]
        lines.append(f"Guidelines (CPIC, DPWG and others): {_count(gr, 'guidelines')}")
        for gl in gls[:10]:
            lines.append(f"  - {gl['name']} (source: {gl['source']})")
        if len(gls) > 10:
            lines.append(f"  ... and {len(gls) - 10} more")
        lines.append("")

        labels = gr["drug_labels"]
        lines.append(f"Drug Labels: {_count(gr, 'drug_labels')}")
        for lb in labels[:10]:
            lines.append(f"  - {lb['name']} (source: {lb['source']}; {lb['testing_level'] or 'no testing level'})")
        if len(labels) > 10:
            lines.append(f"  ... and {len(labels) - 10} more")
        lines.append("")

    for dr in drug_results:
        if not dr.get("found"):
            lines.append(_miss_text("Drug", dr["name"], dr))
            lines.append("")
            continue
        c = dr["chemical"]
        lines.append(f"== DRUG: {c['name']} ==")
        lines.append(f"ClinPGx ID: {c['id']}")
        lines.append(f"Types: {', '.join(c['types'])}")
        lines.extend(_section_warnings(dr))
        lines.append("")

        anns = dr["clinical_annotations"]
        lines.append(f"Clinical Annotations: {_count(dr, 'clinical_annotations')}")
        if anns:
            lines.append(f"  {'Gene':<15s} {'Evidence':<12s} {'Category'}")
            lines.append(f"  {'-'*15} {'-'*12} {'-'*20}")
            seen = set()
            for a in anns[:20]:
                key = (a["gene"], a["evidence_level"])
                if key in seen:
                    continue
                seen.add(key)
                lines.append(
                    f"  {a['gene']:<15s} {a['evidence_level']:<12s} {a['phenotype_category']}"
                )
            if len(anns) > 20:
                lines.append(f"  ... and {len(anns) - 20} more")
        lines.append("")

        gls = dr.get("guidelines", [])
        lines.append(f"Guidelines (CPIC, DPWG and others): {_count(dr, 'guidelines')}")
        for gl in gls[:10]:
            lines.append(f"  - {gl['name']} (source: {gl['source']})")
        if len(gls) > 10:
            lines.append(f"  ... and {len(gls) - 10} more")
        lines.append("")

        labels = dr["drug_labels"]
        lines.append(f"Drug Labels: {_count(dr, 'drug_labels')}")
        for lb in labels[:10]:
            lines.append(f"  - {lb['name']} (source: {lb['source']}; {lb['testing_level'] or 'no testing level'})")
        if len(labels) > 10:
            lines.append(f"  ... and {len(labels) - 10} more")
        lines.append("")

    lines.append("-" * 60)
    lines.append(f"Source: ClinPGx API ({BASE_URL})")
    lines.append("License: CC BY-SA 4.0")
    lines.append("")
    lines.append(DISCLAIMER)

    return "\n".join(lines)


def _guideline_markdown(guidelines: list[dict]) -> list[str]:
    if not guidelines:
        return []
    lines = [
        f"### Guidelines ({len(guidelines)})",
        "",
        "| Guideline | Source | Recommendation | Dosing Info |",
        "|-----------|--------|----------------|-------------|",
    ]
    for gl in guidelines:
        advice, dosing = ("Yes" if gl.get(k) else "No" for k in ("recommendation", "dosing_info"))
        lines.append(f"| {gl['name']} | {gl['source']} | {advice} | {dosing} |")
    return [*lines, ""]


def generate_markdown_report(
    gene_results: list[dict], drug_results: list[dict], query_desc: str
) -> str:
    """Generate a full markdown report."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# ClinPGx Report",
        "",
        f"**Date**: {now}",
        f"**Query**: {query_desc}",
        f"**API**: ClinPGx REST API v1 ({BASE_URL})",
        "**License**: CC BY-SA 4.0",
        "",
        "---",
        "",
    ]

    for gr in gene_results:
        if not gr.get("found"):
            lines.extend(_miss_markdown("Gene", gr["symbol"], gr))
            continue

        g = gr["gene"]
        lines.append(f"## Gene: {g['symbol']}")
        lines.append("")
        lines.append("| Field | Value |")
        lines.append("|-------|-------|")
        lines.append(f"| **Symbol** | {g['symbol']} |")
        lines.append(f"| **Name** | {g['name']} |")
        lines.append(f"| **ClinPGx ID** | {g['id']} |")
        lines.append(f"| **Chromosome** | {g['chr']} |")
        lines.append(f"| **CPIC Gene** | {'Yes' if g['cpic_gene'] else 'No'} |")
        if g["allele_type"]:
            lines.append(f"| **Allele Type** | {g['allele_type']} |")
        lines.append("")
        lines.extend(f"**{w}**\n" for w in _section_warnings(gr))

        anns = gr["clinical_annotations"]
        if anns:
            lines.append(f"### Clinical Annotations ({len(anns)})")
            lines.append("")
            lines.append("| ID | Drug | Variant | Evidence | Category |")
            lines.append("|----|------|---------|----------|----------|")
            for a in anns:
                lines.append(
                    f"| {a['id']} | {a['drug']} | {a.get('variant', '')} | {a['evidence_level']} | {a['phenotype_category']} |"
                )
            lines.append("")

        lines.extend(_guideline_markdown(gr["guidelines"]))

        labels = gr["drug_labels"]
        if labels:
            lines.append(f"### Drug Labels ({len(labels)})")
            lines.append("")
            lines.append("| Label | Drug | Source | Testing Level |")
            lines.append("|-------|------|--------|---------------|")
            for lb in labels:
                lines.append(
                    f"| {lb['name']} | {lb['drug']} | {lb['source']} | {lb['testing_level']} |"
                )
            lines.append("")

    for dr in drug_results:
        if not dr.get("found"):
            lines.extend(_miss_markdown("Drug", dr["name"], dr))
            continue

        c = dr["chemical"]
        lines.append(f"## Drug: {c['name']}")
        lines.append("")
        lines.append("| Field | Value |")
        lines.append("|-------|-------|")
        lines.append(f"| **Name** | {c['name']} |")
        lines.append(f"| **ClinPGx ID** | {c['id']} |")
        lines.append(f"| **Types** | {', '.join(c['types'])} |")
        lines.append("")
        lines.extend(f"**{w}**\n" for w in _section_warnings(dr))

        anns = dr["clinical_annotations"]
        if anns:
            lines.append(f"### Clinical Annotations ({len(anns)})")
            lines.append("")
            lines.append("| ID | Gene | Variant | Evidence | Category |")
            lines.append("|----|------|---------|----------|----------|")
            for a in anns:
                lines.append(
                    f"| {a['id']} | {a['gene']} | {a.get('variant', '')} | {a['evidence_level']} | {a['phenotype_category']} |"
                )
            lines.append("")

        lines.extend(_guideline_markdown(dr.get("guidelines", [])))

        labels = dr["drug_labels"]
        if labels:
            lines.append(f"### Drug Labels ({len(labels)})")
            lines.append("")
            lines.append("| Label | Gene | Source | Testing Level |")
            lines.append("|-------|------|--------|---------------|")
            for lb in labels:
                lines.append(
                    f"| {lb['name']} | {lb['gene']} | {lb['source']} | {lb['testing_level']} |"
                )
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Methods")
    lines.append("")
    lines.append(f"- **Data source**: ClinPGx REST API v1 ({BASE_URL})")
    lines.append("- **Rate limit**: 2 requests/second observed")
    lines.append("- **Cache**: 24-hour local file cache, so data can be up to a day older than the date above")
    lines.append("- **Evidence levels**: 1A (strongest) to 4 (weakest); see https://www.clinpgx.org/page/clinAnnLevels")
    lines.append("")
    lines.append("## Attribution")
    lines.append("")
    lines.append("Data from ClinPGx (PharmGKB + CPIC + PharmCAT), licensed under CC BY-SA 4.0.")
    lines.append("")
    lines.append("## Disclaimer")
    lines.append("")
    lines.append(f"*{DISCLAIMER}*")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CSV output
# ---------------------------------------------------------------------------


def write_csv(filepath: Path, rows: list[dict]):
    """Write a list of dicts as CSV."""
    if not rows:
        return
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def write_tables(
    output_dir: Path, gene_results: list[dict], drug_results: list[dict]
):
    """Write CSV tables from results."""
    tables_dir = output_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    def rows(section: str) -> list[dict]:
        # `query` says which lookup a row answers; one record can match a gene and a drug.
        return [{"query": res.get("symbol") or res.get("name"), **row}
                for res in gene_results + drug_results if res.get("found") for row in res.get(section, [])]

    all_annotations, all_guidelines, all_labels = map(rows, SECTIONS)

    if all_annotations:
        write_csv(tables_dir / "clinical_annotations.csv", all_annotations)
        print(f"  Wrote {len(all_annotations)} clinical annotations")

    if all_guidelines:
        write_csv(tables_dir / "guidelines.csv", all_guidelines)
        print(f"  Wrote {len(all_guidelines)} guidelines")

    if all_labels:
        write_csv(tables_dir / "drug_labels.csv", all_labels)
        print(f"  Wrote {len(all_labels)} drug labels")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="ClinPGx: query the ClinPGx API for pharmacogenomic data"
    )
    parser.add_argument("--gene", help="Single gene symbol (e.g., CYP2D6)")
    parser.add_argument("--drug", help="Single drug name (e.g., warfarin)")
    parser.add_argument(
        "--genes", help="Comma-separated gene symbols (e.g., CYP2D6,CYP2C19)"
    )
    parser.add_argument(
        "--drugs", help="Comma-separated drug names (e.g., warfarin,clopidogrel)"
    )
    parser.add_argument("--output", "-o", help="Output directory for full report")
    parser.add_argument("--demo", action="store_true", help="Run demo with CYP2D6")
    parser.add_argument(
        "--no-cache", action="store_true", help="Skip local cache, always query API"
    )
    parser.add_argument(
        "--cache-dir",
        default=str(Path.home() / ".clawbio" / "clinpgx_cache"),
        help="Cache directory (default: ~/.clawbio/clinpgx_cache/)",
    )
    args = parser.parse_args()

    # Validate
    if not any([args.gene, args.drug, args.genes, args.drugs, args.demo]):
        parser.print_help()
        print("\nError: provide at least one of --gene, --drug, --genes, --drugs, or --demo")
        sys.exit(1)

    # Build query lists
    gene_symbols = []
    drug_names = []

    if args.demo:
        gene_symbols.append(DEMO_GENE)
    if args.gene:
        gene_symbols.append(normalise_symbol(args.gene))
    if args.genes:
        gene_symbols.extend(normalise_symbol(g) for g in args.genes.split(",") if g.strip())
    if args.drug:
        drug_names.append(args.drug.strip().lower())
    if args.drugs:
        drug_names.extend(d.strip().lower() for d in args.drugs.split(",") if d.strip())

    # Deduplicate
    gene_symbols = list(dict.fromkeys(gene_symbols))
    drug_names = list(dict.fromkeys(drug_names))

    query_desc = []
    if gene_symbols:
        query_desc.append(f"Genes: {', '.join(gene_symbols)}")
    if drug_names:
        query_desc.append(f"Drugs: {', '.join(drug_names)}")
    query_str = "; ".join(query_desc)

    total_queries = len(gene_symbols) + len(drug_names)
    print(f"ClinPGx: querying {total_queries} item(s) from {BASE_URL}")
    print()

    # Init client
    cache_dir = Path(args.cache_dir)
    client = ClinPGxClient(cache_dir=cache_dir, use_cache=not args.no_cache)

    # Execute queries
    gene_results = []
    for symbol in gene_symbols:
        try:
            result = query_gene(client, symbol)
            gene_results.append(result)
        except requests.RequestException as e:
            print(f"  ERROR querying gene {symbol}: {e}")
            gene_results.append({"symbol": symbol, "found": False, "error": str(e)})
        print()

    drug_results = []
    for name in drug_names:
        try:
            result = query_drug(client, name)
            drug_results.append(result)
        except requests.RequestException as e:
            print(f"  ERROR querying drug {name}: {e}")
            drug_results.append({"name": name, "found": False, "error": str(e)})
        print()

    status = run_status(gene_results + drug_results)

    # Output
    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Write report
        report = generate_markdown_report(gene_results, drug_results, query_str)
        report_path = output_dir / "report.md"
        report_path.write_text(report)
        print(f"Report written to {report_path}")

        # Write CSV tables
        write_tables(output_dir, gene_results, drug_results)

        # Write standardized result.json
        write_result_json(
            output_dir=output_dir,
            skill="clinpgx",
            version=skill_version(__file__),
            status=status,
            datasets=[] if status == "error" else [
                Dataset("https://api.clinpgx.org", "clinpgx", datetime.now(timezone.utc).date().isoformat())
            ],
            summary=summarise(gene_results, drug_results),
            data={
                "gene_results": gene_results,
                "drug_results": drug_results,
            },
        )

        # Reproducibility bundle
        replay = ["--no-cache"] if args.no_cache else []
        for flag, names in (("--genes", gene_symbols), ("--drugs", drug_names)):
            if names:
                replay += [flag, shlex.quote(",".join(names))]
        write_portable_commands_sh(
            output_dir,
            ReproCommand(
                script_path=Path("skills/clinpgx/clinpgx.py"),
                args=[*replay, "--output", ReproPath(output_dir, anchor="output_dir")],
            ),
        )
        env_path = write_environment_yml(
            output_dir, "clawbio-clinpgx", pip_deps=["requests>=2.28.0"]
        )
        write_checksums(
            [report_path, output_dir / "result.json", env_path,
             *sorted((output_dir / "tables").glob("*.csv"))],
            output_dir,
            anchor=output_dir,
        )

        print(f"\nFull output in {output_dir}/")
    else:
        summary = generate_text_summary(gene_results, drug_results)
        print(summary)

    if status == "error":
        print("ERROR: no lookup succeeded; ClinPGx could not be reached.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
