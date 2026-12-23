#!/usr/bin/env python3
"""
GWAS Polygenic Risk Score Calculator — PGS Catalog integration.

Calculates Polygenic Risk Scores (PRS) from DTC genetic data (23andMe/AncestryDNA)
using the PGS Catalog REST API and pre-curated scoring files.

Usage:
    python gwas_prs.py --input <23andme_file> --trait "type 2 diabetes" --output <dir>
    python gwas_prs.py --input <23andme_file> --pgs-id PGS000031 --output <dir>
    python gwas_prs.py --input <23andme_file> --panel-id CLAWBIO-T2D-8 --output <dir>
    python gwas_prs.py --demo --output /tmp/prs_demo
"""

from __future__ import annotations

import argparse
import os
import gzip
import hashlib
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests

# ---------------------------------------------------------------------------
# Shared library imports
# ---------------------------------------------------------------------------

_SKILL_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _SKILL_DIR.parent.parent
for _import_path in (_PROJECT_ROOT, _SKILL_DIR):
    if str(_import_path) not in sys.path:
        sys.path.insert(0, str(_import_path))

from gwas_prs_repro_bundle import create_reproducibility_bundle  # noqa: E402

from clawbio.common.checksums import sha256_hex  # noqa: E402
from clawbio.common.parsers import genotypes_to_simple, parse_genetic_file  # noqa: E402
from clawbio.common.report import DISCLAIMER as _SHARED_DISCLAIMER  # noqa: E402
from clawbio.common.report import write_result_json  # noqa: E402

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PGS_API_BASE = "https://www.pgscatalog.org/rest"
RATE_LIMIT_INTERVAL = 0.55  # seconds between requests (stay under 2 req/sec)
CACHE_TTL = 86400  # 24 hours
USER_AGENT = "ClawBio-GWAS-PRS/0.2.0"

DISCLAIMER = _SHARED_DISCLAIMER

# Risk category thresholds (percentile-based)
RISK_CATEGORIES = [
    (25, "Low"),
    (75, "Average"),
    (95, "Elevated"),
    (100, "High"),
]

SKILL_DIR = _SKILL_DIR
DATA_DIR = SKILL_DIR / "data"

# ---------------------------------------------------------------------------
# Curated demo panels: offline scoring with reference distributions
# ---------------------------------------------------------------------------
#
# These six entries are ClawBio-curated illustrative panels of well-established
# trait-associated loci. They are NOT PGS Catalog scoring files. The
# ``CLAWBIO-*`` id is the dictionary key and canonical identity. Historical PGS
# accessions remain metadata so old output can be recognised without presenting
# the panel as that Catalog score (issue #356).
#
# `pgs_catalog_id` is per panel, not a blanket None. For five of the six the
# accession belongs to an entirely DIFFERENT published score, so it is None.
# PGS000001 is the exception: that accession really is Mavaddat 2015 PRS77_BC,
# the same trait and the same variant count as this panel, so recording None
# there would discard a true mapping. The bundled file is still not the
# published score; it shares 60 of 77 rsIDs and 31 of those 60 weights differ
# by more than 0.02, so treat it as a lossy derivative, not a copy.
#
# `publication` is the LOCUS reference, not the source of the weights. The
# weights here are approximate and are not the published betas: Vassy 2014 is a
# 62-locus score against this 8-locus panel, and Abraham 2016 is 49,310 SNPs
# against 46. clawbio-bench's own ground truth attributes the T2D betas to
# Morris 2012 / Mahajan 2018. Do not let a reader infer the weights came from
# the cited paper.
#
# Every `pmid` below was resolved against PubMed on 2026-08-21. Three earlier
# citations named papers that had nothing to do with the trait: a
# ventilator-pneumonia nursing paper, the ExAC paper, and a body-fat
# distribution meta-analysis. Do not edit a citation without re-resolving it;
# `tests/test_score_provenance.py` pins them.

CURATED_SCORES: dict[str, dict] = {
    "CLAWBIO-T2D-8": {
        "name": "Curated demo panel: type 2 diabetes (8 loci)",
        "curated_panel_id": "CLAWBIO-T2D-8",
        "legacy_pgs_id": "PGS000013",
        "pgs_catalog_id": None,
        "trait_id": "EFO_0001360",
        "trait": "Type 2 diabetes",
        "variants_count": 8,
        "publication": "Vassy JL et al. (2014) Diabetes",
        "pmid": "24520119",
        "reference_distribution": {
            "mean": 1.12,
            "sd": 0.30,
            "population": "EUR",
        },
    },
    "CLAWBIO-AF-12": {
        "name": "Curated demo panel: atrial fibrillation (12 loci)",
        "curated_panel_id": "CLAWBIO-AF-12",
        "legacy_pgs_id": "PGS000011",
        "pgs_catalog_id": None,
        "trait_id": "EFO_0000275",
        "trait": "Atrial fibrillation",
        "variants_count": 12,
        "publication": "Tada H et al. (2014) Stroke",
        "pmid": "25123217",
        "reference_distribution": {
            "mean": 0.65,
            "sd": 0.23,
            "population": "EUR",
        },
    },
    "CLAWBIO-CAD-46": {
        "name": "Curated demo panel: coronary artery disease (46 loci)",
        "curated_panel_id": "CLAWBIO-CAD-46",
        "legacy_pgs_id": "PGS000004",
        "pgs_catalog_id": None,
        "trait_id": "EFO_0001645",
        "trait": "Coronary artery disease",
        "variants_count": 46,
        "publication": "Abraham G et al. (2016) Eur Heart J",
        "pmid": "27655226",
        "reference_distribution": {
            "mean": 2.84,
            "sd": 0.28,
            "population": "EUR",
        },
    },
    "CLAWBIO-BC-77": {
        "name": "Curated demo panel: breast cancer (77 loci)",
        "curated_panel_id": "CLAWBIO-BC-77",
        "legacy_pgs_id": "PGS000001",
        "pgs_catalog_id": "PGS000001",
        "trait_id": "EFO_0000305",
        "trait": "Breast cancer",
        "variants_count": 77,
        "publication": "Mavaddat N et al. (2015) J Natl Cancer Inst",
        "pmid": "25855707",
        "reference_distribution": {
            "mean": 4.23,
            "sd": 0.54,
            "population": "EUR",
        },
    },
    "CLAWBIO-PC-147": {
        "name": "Curated demo panel: prostate cancer (147 loci)",
        "curated_panel_id": "CLAWBIO-PC-147",
        "legacy_pgs_id": "PGS000057",
        "pgs_catalog_id": None,
        "trait_id": "EFO_0001663",
        "trait": "Prostate cancer",
        "variants_count": 147,
        "publication": "Schumacher FR et al. (2018) Nat Genet",
        "pmid": "29892016",
        "reference_distribution": {
            "mean": 7.11,
            "sd": 0.56,
            "population": "EUR",
        },
    },
    "CLAWBIO-BMI-97": {
        "name": "Curated demo panel: body mass index (97 loci)",
        "curated_panel_id": "CLAWBIO-BMI-97",
        "legacy_pgs_id": "PGS000039",
        "pgs_catalog_id": None,
        "trait_id": "EFO_0004340",
        "trait": "BMI",
        "variants_count": 97,
        "publication": "Locke AE et al. (2015) Nature",
        "pmid": "25673413",
        "reference_distribution": {
            "mean": 2.89,
            "sd": 0.25,
            "population": "EUR",
        },
    },
}

# The pinned clawbio_bench revision in CI still invokes the T2D panel as
# ``--pgs-id PGS000013`` and searches that field in ``prs_results.json``.
# Keep exactly this one explicit compatibility alias until the benchmark can
# request ``CLAWBIO-T2D-8``. The other five historical accessions follow the
# real PGS Catalog path.
LEGACY_PGS_PANEL_COMPAT = {
    "PGS000013": "CLAWBIO-T2D-8",
}

# What the aliased accession really is, so a refusal can say so.
LEGACY_PGS_ACCESSION_FACTS = {
    "PGS000013": "Khera AV et al. 2018, coronary artery disease, 6,630,150 variants",
}

# Issue #356, remaining half. The alias above fires only when the caller opts
# in by setting this variable to a true value. The benchmark workflow sets it
# (.github/workflows/bench-leaderboard.yml); nothing else should. Without it,
# ``--pgs-id PGS000013`` is treated as what it is, a PGS Catalog accession,
# and fetched from the Catalog like any other. Scoring the wrong panel in
# answer to a specific request is never the default.
LEGACY_ALIAS_ENV = "CLAWBIO_ALLOW_LEGACY_PGS_ALIAS"
_TRUE_VALUES = {"1", "true", "yes", "on"}


def legacy_alias_enabled(environ=None) -> bool:
    """True only when ``CLAWBIO_ALLOW_LEGACY_PGS_ALIAS`` holds a true value."""
    env = os.environ if environ is None else environ
    return str(env.get(LEGACY_ALIAS_ENV, "")).strip().lower() in _TRUE_VALUES


def explain_legacy_accession(pgs_id: str, panel_id: str) -> None:
    """Tell the caller what the accession is and how to get the panel instead."""
    facts = LEGACY_PGS_ACCESSION_FACTS.get(pgs_id, "a published PGS Catalog score")
    print(
        f"GWAS-PRS: {pgs_id} is a PGS Catalog accession ({facts}), "
        f"not the curated panel {panel_id}."
    )
    print("  ClawBio does not substitute the panel for the accession.")
    print(f"  For the curated panel use --panel-id {panel_id}.")
    print("  See ClawBio issue #356.")
    print()


# ---------------------------------------------------------------------------
# PGS Catalog API Client
# ---------------------------------------------------------------------------


class PGSCatalogClient:
    """Rate-limited, caching HTTP client for the PGS Catalog REST API."""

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
            cache_dir.mkdir(parents=True, exist_ok=True)

    # --- Rate limiting ---

    def _throttle(self):
        """Enforce minimum interval between API requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < RATE_LIMIT_INTERVAL:
            time.sleep(RATE_LIMIT_INTERVAL - elapsed)
        self._last_request_time = time.time()

    # --- Caching ---

    def _cache_key(self, endpoint: str, params: dict) -> str:
        """Generate a short SHA256 cache key from endpoint + params."""
        raw = f"{endpoint}|{json.dumps(params, sort_keys=True)}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _get_cached(self, key: str) -> Optional[dict]:
        """Return cached response if present and not expired."""
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text())
            if time.time() - data.get("_cached_at", 0) < CACHE_TTL:
                return data.get("response")
        except (json.JSONDecodeError, KeyError):
            pass
        return None

    def _set_cached(self, key: str, response_data):
        """Write response data to cache with timestamp."""
        path = self.cache_dir / f"{key}.json"
        path.write_text(json.dumps({
            "_cached_at": time.time(),
            "response": response_data,
        }, indent=2))

    # --- Core request ---

    def _request(self, endpoint: str, params: dict | None = None) -> dict:
        """Core GET request with caching, rate limiting, and 429 retry."""
        params = params or {}
        cache_key = self._cache_key(endpoint, params)

        if self.use_cache:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached

        self._throttle()
        url = f"{PGS_API_BASE}/{endpoint}"
        resp = self.session.get(url, params=params, timeout=30)

        if resp.status_code == 429:
            retry_after = float(resp.headers.get("Retry-After", "5"))
            print(f"  Rate limited (429), waiting {retry_after}s...")
            time.sleep(retry_after)
            resp = self.session.get(url, params=params, timeout=30)

        resp.raise_for_status()
        data = resp.json()

        if self.use_cache:
            self._set_cached(cache_key, data)

        return data

    # --- Public API methods ---

    def search_traits(self, term: str) -> list[dict]:
        """Search PGS Catalog traits by keyword.

        Returns list of trait dicts with 'id' (EFO ID) and 'label'.
        """
        data = self._request("trait/search", {"term": term})
        results = data.get("results", [])
        traits = []
        for item in results:
            traits.append({
                "id": item.get("id", ""),
                "label": item.get("label", ""),
                "description": item.get("description", ""),
                "associated_pgs_ids": item.get("associated_pgs_ids", []),
            })
        return traits

    def get_score_metadata(self, pgs_id: str) -> dict:
        """Get metadata for a specific PGS score.

        Returns dict with score metadata including trait, variant count, etc.
        """
        data = self._request(f"score/{pgs_id}")
        return data

    def search_scores_by_trait(self, trait_id: str) -> list[dict]:
        """Search scores associated with an EFO trait ID.

        Handles API pagination (the API returns 'next' URL).
        Returns list of score metadata dicts.
        """
        all_scores = []
        endpoint = "score/search"
        params = {"trait_id": trait_id}

        while True:
            data = self._request(endpoint, params)
            results = data.get("results", [])
            all_scores.extend(results)

            next_url = data.get("next")
            if not next_url:
                break

            # Parse the next URL to extract endpoint and params
            # The 'next' field is a full URL, so we need to request it directly
            self._throttle()
            resp = self.session.get(next_url, timeout=30)
            if resp.status_code == 429:
                retry_after = float(resp.headers.get("Retry-After", "5"))
                time.sleep(retry_after)
                resp = self.session.get(next_url, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            results = data.get("results", [])
            all_scores.extend(results)
            next_url = data.get("next")
            if not next_url:
                break
            # Continue loop with the new next URL — re-encode as params
            # to keep the caching/throttle flow, we break and use direct URL
            # Actually, we need to keep paginating with direct URLs
            while next_url:
                self._throttle()
                resp = self.session.get(next_url, timeout=30)
                if resp.status_code == 429:
                    retry_after = float(resp.headers.get("Retry-After", "5"))
                    time.sleep(retry_after)
                    resp = self.session.get(next_url, timeout=30)
                resp.raise_for_status()
                data = resp.json()
                all_scores.extend(data.get("results", []))
                next_url = data.get("next")
            break

        return all_scores

    def download_scoring_file(
        self, pgs_id: str, build: str = "GRCh37"
    ) -> Path:
        """Download the harmonized scoring file from EBI FTP.

        URL pattern:
            https://ftp.ebi.ac.uk/pub/databases/spot/pgs/scores/{pgs_id}/
            ScoringFiles/Harmonized/{pgs_id}_hmPOS_{build}.txt.gz

        The gzipped file is cached locally. Returns the local file path.
        """
        filename = f"{pgs_id}_hmPOS_{build}.txt.gz"
        local_path = self.cache_dir / filename

        if self.use_cache and local_path.exists():
            # Check file age for cache TTL
            age = time.time() - local_path.stat().st_mtime
            if age < CACHE_TTL:
                return local_path

        url = (
            f"https://ftp.ebi.ac.uk/pub/databases/spot/pgs/scores/"
            f"{pgs_id}/ScoringFiles/Harmonized/{filename}"
        )
        self._throttle()
        print(f"  Downloading {filename}...")
        resp = self.session.get(url, timeout=120, stream=True)

        if resp.status_code == 429:
            retry_after = float(resp.headers.get("Retry-After", "5"))
            print(f"  Rate limited (429), waiting {retry_after}s...")
            time.sleep(retry_after)
            resp = self.session.get(url, timeout=120, stream=True)

        resp.raise_for_status()

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        with open(local_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                f.write(chunk)

        return local_path


# ---------------------------------------------------------------------------
# Genotype parser — delegates to clawbio.common.parsers
# ---------------------------------------------------------------------------


def detect_format(lines: list[str]) -> str:
    """Detect file format from a list of header lines.

    Thin wrapper around clawbio.common.parsers.detect_format for backward
    compatibility with tests that pass lines rather than a file path.
    """
    from clawbio.common.parsers import detect_format as _detect_fmt
    import tempfile, os
    # Write lines to a temp file so the shared detector can inspect them
    fd, tmp = tempfile.mkstemp(suffix=".txt")
    try:
        with os.fdopen(fd, "w") as f:
            f.write("\n".join(lines))
        return _detect_fmt(Path(tmp))
    finally:
        os.unlink(tmp)


def load_genotypes(path: str | Path) -> tuple[str, int, dict[str, str]]:
    """Parse a DTC genotype file via the shared parser.

    Supports .gz files, 23andMe (tab-separated) and AncestryDNA
    (comma-separated) formats.

    Returns:
        (format_name, total_snps, {rsid: genotype_string})
    """
    from clawbio.common.parsers import detect_format as _detect_fmt

    path = Path(path)
    fmt = _detect_fmt(path)
    records = parse_genetic_file(str(path))
    genotypes = genotypes_to_simple(records)
    return fmt, len(genotypes), genotypes


# Backward-compatible alias
parse_genotype_file = load_genotypes


# ---------------------------------------------------------------------------
# Scoring file parser — PGS Catalog harmonized TSV
# ---------------------------------------------------------------------------

CURATED_PANEL_MARKER = "#clawbio_panel=curated_demo"


def curated_panel_path(panel_id: str, build: str = "GRCh37") -> Path:
    """Return the bundled file for a canonical ``CLAWBIO-*`` panel id."""
    normalized = panel_id.strip().upper()
    if normalized not in CURATED_SCORES:
        raise KeyError(normalized)
    return DATA_DIR / f"{normalized}_{build}.txt"


def is_curated_demo_panel(filepath: str | Path) -> bool:
    """True if `filepath` is a bundled ClawBio demo panel, not a catalog score.

    The demo panels live at the same path the download cache uses, so without
    this check a request for a real accession is answered from the local
    lookalike and never reaches the API. That is issue #356: `--pgs-id
    PGS000013` returned an 8-variant type 2 diabetes panel in place of the
    real PGS000013 (Khera 2018, coronary artery disease, 6,630,150 variants).

    Reads only the leading comment block, so it is cheap on large real files
    and safe on a missing or unreadable path.
    """
    path = Path(filepath)
    try:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt") as handle:  # type: ignore[operator]
            for line in handle:
                if not line.startswith("#"):
                    return False
                if line.strip() == CURATED_PANEL_MARKER:
                    return True
    except (OSError, EOFError, UnicodeDecodeError):
        return False
    return False


class ScoringFileError(ValueError):
    """A scoring file carries a value that cannot be scored.

    Raised rather than scoring around it: a weight of ``NaN`` used to reach
    the sum, turn ``raw_score`` into ``nan``, and come back out of
    ``_assign_risk_category`` as "High", because ``nan <= threshold`` is False
    for every band and the loop fell through to its last label. The message
    names the file, the 1-based line and the column, so the user can fix the
    row.
    """


def parse_scoring_file(filepath: str | Path) -> list[dict]:
    """Parse a PGS Catalog harmonized scoring file (TSV, may be gzipped).

    The file has comment lines starting with '#' (including metadata like
    #pgs_id=...), then a header line, then data rows.

    Key columns: hm_rsID (or rsID), effect_allele, effect_weight,
    optionally other_allele, allelefrequency_effect.

    Returns:
        List of dicts with keys: rsid, effect_allele, effect_weight,
        other_allele (optional), allele_freq (optional).

    Raises:
        ScoringFileError: a weight is not finite, or an effect allele
            frequency is outside 0 to 1. Both would otherwise produce a
            confident score from a value that carries no information.
    """
    filepath = Path(filepath)

    if str(filepath).endswith(".gz"):
        with gzip.open(filepath, "rt", errors="replace") as fh:
            raw_lines = fh.readlines()
    else:
        raw_lines = filepath.read_text(errors="replace").splitlines(keepends=True)

    # Separate comment lines from data. The 1-based line number of the file
    # travels with each row so an error can name it.
    header_line = None
    data_lines: list[tuple[int, str]] = []
    for lineno, line in enumerate(raw_lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if header_line is None:
            header_line = stripped
            continue
        if stripped:
            data_lines.append((lineno, stripped))

    if header_line is None:
        return []

    # Parse header — find relevant column indices
    headers = header_line.split("\t")
    col_map: dict[str, int] = {}
    for i, h in enumerate(headers):
        col_map[h.strip().lower()] = i

    # Identify rsID column (prefer hm_rsID over rsID)
    rsid_col = col_map.get("hm_rsid", col_map.get("rsid"))
    effect_allele_col = col_map.get("effect_allele")
    weight_col = col_map.get("effect_weight")
    other_allele_col = col_map.get("other_allele", col_map.get("hm_inferOtherAllele"))
    freq_col = col_map.get("allelefrequency_effect")

    if rsid_col is None or effect_allele_col is None or weight_col is None:
        print(f"  WARNING: Scoring file missing required columns. "
              f"Found: {list(col_map.keys())}")
        return []

    name = Path(filepath).name
    variants = []
    # (rsid, effect_allele) pairs already seen. A multi-allelic site has one
    # row per ALT allele, which is legitimate; the same rsID with the same
    # effect allele twice is not, and would add that variant's contribution
    # to the score twice.
    seen: set[tuple[str, str]] = set()
    for lineno, line in data_lines:
        cols = line.split("\t")
        if len(cols) <= max(rsid_col, effect_allele_col, weight_col):
            continue

        rsid = cols[rsid_col].strip()
        # Skip rows without a valid rsID
        if not rsid or not rsid.startswith("rs"):
            continue

        effect_allele = cols[effect_allele_col].strip().upper()
        # A harmonised scoring file spells alleles in ACGT, indels included.
        # Anything else cannot be matched against a genotype: an empty effect
        # allele silently matches nothing, and a deletion spelled "-" collides
        # with the no-call spelling DTC files use.
        if not effect_allele or set(effect_allele) - BASES:
            raise ScoringFileError(
                f"{name} line {lineno}, column 'effect_allele': "
                f"{effect_allele!r} is not a sequence of A, C, G or T "
                f"(variant {rsid})."
            )
        raw_weight = cols[weight_col].strip()
        try:
            weight = float(raw_weight)
        except (ValueError, IndexError):
            continue
        # float() accepts "NaN", "inf" and "-inf". A non-finite weight makes
        # the whole score non-finite and the risk category meaningless, so the
        # file is refused with the row named rather than scored.
        if not math.isfinite(weight):
            raise ScoringFileError(
                f"{name} line {lineno}, column 'effect_weight': "
                f"{raw_weight!r} is not a finite number "
                f"(variant {rsid}). A polygenic score cannot be computed "
                f"from a non-finite weight."
            )

        variant: dict = {
            "rsid": rsid,
            "effect_allele": effect_allele,
            "effect_weight": weight,
        }

        # Optional: other allele. When it is there it decides what counts as a
        # copy of the effect allele, so a malformed one is refused rather than
        # dropped: `other_allele` equal to `effect_allele` would make a
        # reference homozygote decode as two copies of the effect allele.
        if other_allele_col is not None and other_allele_col < len(cols):
            oa = cols[other_allele_col].strip().upper()
            if oa:
                if set(oa) - BASES:
                    raise ScoringFileError(
                        f"{name} line {lineno}, column 'other_allele': "
                        f"{oa!r} is not a sequence of A, C, G or T "
                        f"(variant {rsid})."
                    )
                if oa == effect_allele:
                    raise ScoringFileError(
                        f"{name} line {lineno}: variant {rsid} gives the same "
                        f"allele {oa!r} as both effect_allele and "
                        f"other_allele, so no genotype can be read as a "
                        f"dosage of it."
                    )
                variant["other_allele"] = oa

        # Optional: allele frequency. A frequency is a probability, so a value
        # outside 0 to 1 cannot be one; it would give a negative variance in
        # the Hardy-Weinberg null of estimate_percentile. An unparseable or
        # empty cell is not an error -- real harmonised files leave it blank --
        # but an out-of-range number is.
        if freq_col is not None and freq_col < len(cols):
            raw_freq = cols[freq_col].strip()
            try:
                freq = float(raw_freq)
            except (ValueError, IndexError):
                freq = None
            if freq is not None:
                if not math.isfinite(freq) or not (0.0 <= freq <= 1.0):
                    raise ScoringFileError(
                        f"{name} line {lineno}, column "
                        f"'allelefrequency_effect': {raw_freq!r} is not a "
                        f"frequency between 0 and 1 (variant {rsid})."
                    )
                variant["allele_freq"] = freq

        key = (rsid, effect_allele)
        if key in seen:
            raise ScoringFileError(
                f"{name} line {lineno}: variant {rsid} appears more than once "
                f"with effect allele {effect_allele!r}, which would count its "
                f"contribution to the score twice."
            )
        seen.add(key)

        variants.append(variant)

    return variants


# ---------------------------------------------------------------------------
# PRS Calculator
# ---------------------------------------------------------------------------


BASES = frozenset("ACGT")

# Why a genotype could not be read as a dosage of the effect allele. These
# travel into per_variant["reason"], prs_variants.csv and the report, so a
# variant that was not scored says why it was not scored.
DOSAGE_REASON_NOT_A_CALL = "genotype_not_in_variant_alleles"
DOSAGE_REASON_AMBIGUOUS = "genotype_ambiguous"
DOSAGE_REASON_NO_OTHER_ALLELE = "effect_allele_needs_other_allele"

DOSAGE_REASON_TEXT = {
    DOSAGE_REASON_NOT_A_CALL: (
        "the genotype cannot be read as one or two copies of this variant's "
        "effect or other allele"
    ),
    DOSAGE_REASON_AMBIGUOUS: (
        "the genotype can be read as more than one combination of this "
        "variant's alleles, and the readings disagree on the dosage"
    ),
    DOSAGE_REASON_NO_OTHER_ALLELE: (
        "the scoring file gives no other_allele, so a multi-base effect "
        "allele cannot be matched against the genotype unambiguously"
    ),
}


def _decodings(genotype: str, alleles: tuple[str, ...]) -> list[tuple[str, ...]]:
    """Every way to read `genotype` as one or two whole alleles.

    One allele is a hemizygous call (chrX in males, chrY, chrM); two is the
    diploid case. Nothing longer: three copies of an allele is not a diploid
    genotype, and counting characters was what let `GT=1/1/1` out of a VCF
    score a dosage of 3.
    """
    found = []
    for a in alleles:
        if genotype == a:
            found.append((a,))
        elif genotype.startswith(a):
            rest = genotype[len(a):]
            for b in alleles:
                if rest == b:
                    found.append((a, b))
    return found


def compute_allele_dosage(
    genotype: str,
    effect_allele: str,
    other_allele: str | None = None,
) -> int | None:
    """Dosage of the effect allele, or None when the genotype is not a call.

    The genotype is decoded as one or two **whole alleles** drawn from the
    variant's own pair, not scanned character by character. At an indel site
    written ``REF=AT ALT=A``, ``parse_vcf`` spells a hom-reference call
    ``ATAT``; read as whole alleles that is other+other, dosage 0, where
    counting characters found two ``A`` and returned 2 -- a maximal
    contribution for someone carrying no copy of the effect allele.

    Args:
        genotype: Genotype string, e.g. 'AG', 'AA', 'A' (hemizygous), 'ATAT'.
        effect_allele: The scoring file's effect allele, e.g. 'A' or 'AT'.
        other_allele: The scoring file's other allele, when it has one.

    Returns:
        0, 1 or 2 (0 or 1 for a hemizygous call), or None when the genotype
        is not a call in this variant's alleles: a no-call (``--``, ``00``,
        23andMe's ``II``/``DD``), a third allele, a genotype reported on the
        opposite strand, or more than two copies. None means "not scored",
        never "dosage 0": `calculate_prs` keeps those out of `variants_used`
        and out of `overlap_fraction`.

    Strands are never flipped. A genotype whose alleles are the complements
    of the scoring file's is a build or strand mismatch the caller has to
    resolve, and guessing would silently invert that variant's contribution.
    At a palindromic site (A/T or C/G) the complement of the allele pair is
    the pair, so a flip there cannot be detected from the genotype at all;
    SKILL.md states that both supported DTC formats report the forward strand.

    Two readings of the same genotype can disagree when one allele is a prefix
    of the other (effect `A`, other `AA`, genotype `AA`); the dosage is then
    None. `parse_scoring_file` refuses a row that names the same allele twice,
    so the degenerate case of that cannot reach here from a file.
    """
    dosage, _reason = decode_dosage(genotype, effect_allele, other_allele)
    return dosage


def decode_dosage(
    genotype: str,
    effect_allele: str,
    other_allele: str | None = None,
) -> tuple[int | None, str | None]:
    """`compute_allele_dosage`, with the reason when it answers None.

    Returns (dosage, None) or (None, reason), where reason is one of the
    ``DOSAGE_REASON_*`` codes.
    """
    effect = (effect_allele or "").strip().upper()
    other = (other_allele or "").strip().upper() or None
    gt = (genotype or "").strip().upper()

    if not gt or not effect:
        return None, DOSAGE_REASON_NOT_A_CALL

    if other:
        alleles = (effect, other) if other != effect else (effect,)
    elif len(effect) == 1 and effect in BASES:
        # No other_allele in the file. Any single base can then stand for the
        # other allele, which is as far as the data allows: a third allele at
        # a tri-allelic site is indistinguishable from the real other allele.
        alleles = tuple(sorted(BASES | {effect}))
    else:
        # A multi-base effect allele with no other allele to anchor it. 'AT'
        # against the genotype 'ATAT' could be one copy or two, and the file
        # does not say which.
        return None, DOSAGE_REASON_NO_OTHER_ALLELE

    decodings = _decodings(gt, alleles)
    if not decodings:
        return None, DOSAGE_REASON_NOT_A_CALL

    dosages = {sum(1 for a in d if a == effect) for d in decodings}
    if len(dosages) > 1:
        return None, DOSAGE_REASON_AMBIGUOUS
    return dosages.pop(), None


def calculate_prs(
    genotype_dict: dict[str, str],
    scoring_variants: list[dict],
) -> dict:
    """Calculate Polygenic Risk Score = sum(weight * dosage).

    Args:
        genotype_dict: {rsid: genotype_string} from parsed genotype file.
        scoring_variants: List of variant dicts from parse_scoring_file().

    Returns:
        Dict with: raw_score, variants_used, variants_total,
        variants_missing, variants_unscorable, overlap_fraction,
        scored_variants, per_variant details.

    Every scoring variant lands in exactly one of three states, and
    ``variants_used + variants_missing + variants_unscorable`` always equals
    ``variants_total``:

    * **scored** -- the rsID is in the genotype file and the genotype reads as
      a dosage of this variant's alleles.
    * **missing** -- the rsID is not in the genotype file. SKILL.md: missing
      genotypes are excluded from the sum.
    * **unscorable** -- the rsID is there but the genotype is not a call in
      this variant's alleles (no-call, third allele, opposite strand, more
      than two copies). It contributes nothing and, unlike before, is not
      counted towards ``overlap_fraction``: a variant that was read but could
      not be scored is not coverage.
    """
    raw_score = 0.0
    variants_used = 0
    variants_missing = 0
    variants_unscorable = 0
    per_variant: list[dict] = []
    scored_variants: list[dict] = []

    for sv in scoring_variants:
        rsid = sv["rsid"]
        effect_allele = sv["effect_allele"]
        weight = sv["effect_weight"]
        row = {
            "rsid": rsid,
            "effect_allele": effect_allele,
            "other_allele": sv.get("other_allele"),
            "genotype": None,
            "dosage": None,
            "weight": weight,
            "contribution": 0.0,
            "status": "missing",
            "reason": None,
        }

        if rsid not in genotype_dict:
            variants_missing += 1
            per_variant.append(row)
            continue

        genotype = genotype_dict[rsid]
        dosage, reason = decode_dosage(
            genotype, effect_allele, sv.get("other_allele")
        )
        row["genotype"] = genotype
        if dosage is None:
            variants_unscorable += 1
            row["status"] = "unscorable"
            row["reason"] = reason
            per_variant.append(row)
            continue

        contribution = weight * dosage
        raw_score += contribution
        variants_used += 1
        row["dosage"] = dosage
        row["contribution"] = contribution
        row["status"] = "scored"
        per_variant.append(row)
        scored_variants.append(sv)

    variants_total = len(scoring_variants)
    overlap = variants_used / variants_total if variants_total > 0 else 0.0

    return {
        "raw_score": raw_score,
        "variants_used": variants_used,
        "variants_total": variants_total,
        "variants_missing": variants_missing,
        "variants_unscorable": variants_unscorable,
        "overlap_fraction": overlap,
        # The scoring-file rows that went into raw_score, in file order.
        # estimate_percentile builds its null distribution from exactly these,
        # so the score and the distribution cover the same variants.
        "scored_variants": scored_variants,
        "per_variant": per_variant,
    }


# ---------------------------------------------------------------------------
# Percentile Estimator
# ---------------------------------------------------------------------------


def _percentile_from_z(z: float) -> float:
    """Compute the CDF of the standard normal distribution at z.

    Uses math.erf for an exact closed-form calculation.

    Returns:
        Percentile as a value between 0 and 100.
    """
    return 50.0 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _assign_risk_category(percentile: float) -> str | None:
    """Map a percentile (0-100) to a risk category label.

    A percentile exactly on a threshold belongs to the band below it: 25.0 is
    "Low" and 95.0 is "Elevated". Callers must pass the percentile they are
    going to print, rounded as they will print it, so that the band and the
    number in the report agree.

    Returns None for a non-finite percentile. `nan <= threshold` is False for
    every band, so the loop used to fall through to its final "High" and
    report a confident category for a score that had none.
    """
    if not math.isfinite(percentile):
        return None
    for threshold, label in RISK_CATEGORIES:
        if percentile <= threshold:
            return label
    return "High"


# Why no percentile could be estimated. Reported in prs_results.json as
# `percentile_reason` and rendered in prs_report.md, so "no percentile" always
# comes with the reason rather than an empty cell.
PCT_REASON_NO_REFERENCE = "no_reference_distribution"
PCT_REASON_PARTIAL_COVERAGE = "curated_reference_needs_full_panel"
PCT_REASON_FREQ_COVERAGE = "frequencies_missing_for_scored_variants"
PCT_REASON_TOO_FEW_FREQS = "too_few_variants_with_frequencies"
PCT_REASON_NO_VARIANCE = "reference_distribution_has_no_variance"
PCT_REASON_NOT_FINITE = "score_not_finite"
PCT_REASON_NO_VARIANTS_SCORED = "no_variants_scored"

PCT_REASON_TEXT = {
    PCT_REASON_NO_REFERENCE: (
        "no reference distribution is available for this score: it has no "
        "curated mean and SD, and its scoring file carries no effect allele "
        "frequencies"
    ),
    PCT_REASON_PARTIAL_COVERAGE: (
        "the curated reference mean and SD describe the whole panel, and not "
        "every variant of the panel was scored, so the score and the "
        "reference distribution would not cover the same variants"
    ),
    PCT_REASON_FREQ_COVERAGE: (
        "some scored variants carry no effect allele frequency, so a "
        "distribution over exactly the scored variants cannot be built"
    ),
    PCT_REASON_TOO_FEW_FREQS: (
        "fewer than three variants were scored, too few for a normal "
        "approximation to the score distribution"
    ),
    PCT_REASON_NO_VARIANCE: (
        "the reference distribution has zero variance, so no percentile is "
        "defined"
    ),
    PCT_REASON_NOT_FINITE: "the raw score is not a finite number",
    PCT_REASON_NO_VARIANTS_SCORED: "no variant of this score was scored",
}

# Minimum number of variants behind a normal approximation. Already the
# threshold this skill used for the allele-frequency tier; kept, and now
# applied to the variants actually scored rather than to whichever rows
# happened to carry a frequency.
MIN_VARIANTS_FOR_NORMAL_APPROX = 3


def _percentile_result(z: float, method: str, population: str, n: int) -> dict:
    """Finish a percentile result from a z-score.

    The percentile is rounded first and the risk band is read off the rounded
    value, so the band in the report always agrees with the percentile printed
    beside it. Before, the band came from the unrounded percentile, and 94.96
    and 95.04 both printed "95.0" with the bands "Elevated" and "High".
    """
    pct = round(_percentile_from_z(z), 1)
    return {
        "percentile": pct,
        "method": method,
        "risk_category": _assign_risk_category(pct),
        "z_score": round(z, 3),
        "reference_population": population,
        "variants_in_distribution": n,
        "reason": None,
    }


def _percentile_unavailable(reason: str, n: int = 0) -> dict:
    return {
        "percentile": None,
        "method": "unavailable",
        "risk_category": None,
        "z_score": None,
        "reference_population": None,
        "variants_in_distribution": n,
        "reason": reason,
    }


def estimate_percentile(
    raw_score: float,
    score_id: str,
    scoring_variants: list[dict],
    prs: dict | None = None,
) -> dict:
    """Estimate percentile rank using a tiered approach.

    Tier 1: the curated reference distribution (mean/SD), which describes the
        whole panel, so it is used only when the whole panel was scored.
    Tier 2: a Hardy-Weinberg distribution built from the effect allele
        frequencies of **exactly the variants that were scored**.
    Tier 3: None, with a reason.

    A percentile only means something if the score and the distribution it is
    placed in cover the same variants. Two ways that failed before:

    * tier 2 summed its expected score and variance over whichever rows
      carried a frequency, scored or not. With 3 of 77 frequencies present the
      z-score came out at 135 and the percentile at 100.0, "High"; with every
      frequency present but only 8 of 77 variants genotyped, eight homozygous
      effect-allele calls -- the highest-risk genotype available -- came out at
      the 0.0th percentile, "Low".
    * tier 1 compared a partial score with a full-panel mean and SD, which is
      biased the same way, downwards in proportion to the missing weight.

    Args:
        raw_score: The score from `calculate_prs`.
        score_id: Canonical score identity, for the curated lookup.
        scoring_variants: Every variant of the scoring file.
        prs: The result dict from `calculate_prs`, which says which variants
            were scored. Required for any percentile: without it the coverage
            cannot be checked, and an unchecked percentile is the bug above.

    Returns:
        Dict with: percentile (float or None), method (str),
        risk_category (str or None), z_score (float or None),
        reference_population (str or None), variants_in_distribution (int,
        the number of variants behind the percentile) and reason (str or
        None, a PCT_REASON_* code when no percentile could be estimated).
    """
    if not math.isfinite(raw_score):
        return _percentile_unavailable(PCT_REASON_NOT_FINITE)

    if prs is None:
        # No coverage information: treat the whole file as scored only if the
        # caller has no genotypes to contradict it. Callers in this skill pass
        # prs; this branch keeps a bare three-argument call honest by refusing
        # rather than assuming full coverage.
        return _percentile_unavailable(PCT_REASON_PARTIAL_COVERAGE)

    scored = prs.get("scored_variants")
    if scored is None:
        return _percentile_unavailable(PCT_REASON_PARTIAL_COVERAGE)
    n_scored = len(scored)
    if n_scored == 0:
        return _percentile_unavailable(PCT_REASON_NO_VARIANTS_SCORED)

    full_panel = n_scored == len(scoring_variants)

    # Tier 1: curated reference distribution, whole panel only.
    curated = CURATED_SCORES.get(score_id)
    has_curated = bool(curated and "reference_distribution" in curated)
    if has_curated and full_panel:
        ref = curated["reference_distribution"]
        mean = ref["mean"]
        sd = ref["sd"]
        if sd > 0:
            return _percentile_result(
                (raw_score - mean) / sd,
                "curated_reference",
                ref.get("population", "EUR"),
                n_scored,
            )
        return _percentile_unavailable(PCT_REASON_NO_VARIANCE, n_scored)

    # Tier 2: Hardy-Weinberg distribution over exactly the scored variants.
    # E[PRS] = sum(2 * freq * weight), Var[PRS] = sum(2 * freq * (1-freq) * weight^2).
    # A monomorphic variant (freq 0 or 1) is kept: it shifts the expected
    # score and adds no variance, which is what it does to the real score too.
    with_freq = [sv for sv in scored if "allele_freq" in sv]
    if len(with_freq) < n_scored:
        return _percentile_unavailable(
            PCT_REASON_FREQ_COVERAGE if with_freq
            else (PCT_REASON_PARTIAL_COVERAGE if has_curated
                  else PCT_REASON_NO_REFERENCE),
            n_scored,
        )
    if n_scored < MIN_VARIANTS_FOR_NORMAL_APPROX:
        return _percentile_unavailable(PCT_REASON_TOO_FEW_FREQS, n_scored)

    expected = 0.0
    variance = 0.0
    for sv in with_freq:
        freq = sv["allele_freq"]
        w = sv["effect_weight"]
        expected += 2.0 * freq * w
        variance += 2.0 * freq * (1.0 - freq) * (w ** 2)

    if variance <= 0:
        return _percentile_unavailable(PCT_REASON_NO_VARIANCE, n_scored)

    population = (
        "estimated (allele freq, scored variants only)"
        if not full_panel
        else "estimated (allele freq)"
    )
    return _percentile_result(
        (raw_score - expected) / math.sqrt(variance),
        "allele_frequency_estimate",
        population,
        n_scored,
    )


# ---------------------------------------------------------------------------
# Report Generator
# ---------------------------------------------------------------------------


SKIP_REASON_LOW_OVERLAP = "overlap_below_min_overlap"
SKIP_REASON_NO_VARIANTS = "no_valid_variants"


def skipped_score_record(
    identity: dict, prs: dict, min_overlap: float
) -> Optional[dict]:
    """The record kept for a score the ``--min-overlap`` gate withholds.

    Returns None when the overlap clears the gate and the score is calculated.
    The record carries what a reader needs to see why no result exists: the
    score's identity, how many of its variants were found, and the bar.
    """
    if not (prs["overlap_fraction"] < min_overlap):
        return None
    return {
        **identity,
        "reason": SKIP_REASON_LOW_OVERLAP,
        "variants_used": prs["variants_used"],
        "variants_total": prs["variants_total"],
        "overlap_fraction": prs["overlap_fraction"],
        "min_overlap": min_overlap,
    }


def _report_header(input_info: dict, args: argparse.Namespace) -> list[str]:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return [
        "# GWAS Polygenic Risk Score Report",
        "",
        f"**Date**: {now}",
        f"**Tool**: ClawBio GWAS-PRS v0.2.0",
        f"**Input file**: {input_info.get('filepath', 'N/A')}",
        f"**Format detected**: {input_info.get('format', 'N/A')}",
        f"**Total SNPs in file**: {input_info.get('total_snps', 'N/A'):,}",
        f"**Genome build**: {args.build}",
        "",
        "---",
        "",
    ]


def _skipped_scores_section(skipped: list[dict]) -> list[str]:
    """Markdown for the scores that were requested and not calculated."""
    lines = [
        "## Scores Not Calculated",
        "",
        "These scores were requested and withheld. No result is reported for them.",
        "",
        "| Score ID | Trait | Variants matched | Overlap | Reason | Source |",
        "|----------|-------|------------------|---------|--------|--------|",
    ]
    for s in skipped:
        if s["reason"] == SKIP_REASON_LOW_OVERLAP:
            matched = f"{s['variants_used']}/{s['variants_total']}"
            overlap = f"{s['overlap_fraction'] * 100:.1f}%"
            reason = f"below `--min-overlap` {s['min_overlap'] * 100:.0f}%"
        else:
            matched = "0/0"
            overlap = "N/A"
            reason = "scoring file has no usable variants"
        source = (
            "ClawBio curated demo panel, NOT a PGS Catalog score"
            if s.get("curated_demo_panel")
            else "PGS Catalog"
        )
        lines.append(
            f"| {s['score_id']} | {s.get('trait', 'Unknown')} | {matched} "
            f"| {overlap} | {reason} | {source} |"
        )
    lines += [
        "",
        (
            "A score is calculated only when the share of its variants found in the "
            "genotype file reaches `--min-overlap`. Below that it is withheld rather "
            "than calculated from a subset of its variants."
        ),
        "",
    ]
    return lines


def generate_no_score_report(
    skipped: list[dict],
    input_info: dict,
    args: argparse.Namespace,
) -> str:
    """Report for a run in which no requested score was calculated."""
    lines = _report_header(input_info, args)
    lines += [
        "## Summary",
        "",
        (
            "No polygenic risk score was calculated. Every requested score was "
            "withheld for the reason given below, so this report carries no result."
        ),
        "",
    ]
    lines += _skipped_scores_section(skipped)
    lines += ["## Disclaimer", "", f"*{DISCLAIMER}*", ""]
    return "\n".join(lines)


def generate_report(
    results: list[dict],
    input_info: dict,
    args: argparse.Namespace,
    skipped: Optional[list[dict]] = None,
) -> str:
    """Generate a Markdown report from PRS results.

    Args:
        results: List of per-score result dicts, each containing:
            score_id, pgs_id, trait, prs (from calculate_prs), percentile_info
            (from estimate_percentile), metadata, scoring_variants.
        input_info: Dict with format, total_snps, filepath.
        args: CLI args namespace.
        skipped: Records from skipped_score_record for scores that were
            requested and not calculated; listed in their own section.

    Returns:
        Markdown string.
    """
    lines = _report_header(input_info, args)

    # ----- Summary table -----
    lines.append("## Summary")
    lines.append("")
    lines.append(
        "| Score ID | Trait | Raw Score | Percentile | Risk Category | Overlap |"
    )
    lines.append(
        "|--------|-------|-----------|------------|---------------|---------|"
    )

    for r in results:
        score_id = r["score_id"]
        trait = r.get("trait", "Unknown")
        prs = r["prs"]
        pct_info = r["percentile_info"]
        raw = f"{prs['raw_score']:.4f}"
        pct = (
            f"{pct_info['percentile']:.1f}%"
            if pct_info["percentile"] is not None
            else "not estimated"
        )
        risk = pct_info.get("risk_category") or "not assigned"
        overlap = f"{prs['overlap_fraction'] * 100:.1f}%"
        lines.append(
            f"| {score_id} | {trait} | {raw} | {pct} | {risk} | {overlap} |"
        )

    lines.append("")

    # ----- Overlap warnings -----
    low_overlap = [r for r in results if r["prs"]["overlap_fraction"] < 0.70]
    if low_overlap:
        lines.append("### Overlap Warnings")
        lines.append("")
        lines.append(
            "> **Warning**: The following scores have < 70% SNP overlap with "
            "your genotype file. Results should be interpreted with caution."
        )
        lines.append("")
        for r in low_overlap:
            prs = r["prs"]
            lines.append(
                f"- **{r['score_id']}** ({r.get('trait', '')}): "
                f"{prs['variants_used']}/{prs['variants_total']} variants "
                f"({prs['overlap_fraction'] * 100:.1f}% overlap)"
            )
        lines.append("")

    # ----- Scores requested and withheld -----
    if skipped:
        lines += _skipped_scores_section(skipped)

    # ----- Per-score detail sections -----
    lines.append("---")
    lines.append("")
    lines.append("## Score Details")
    lines.append("")

    for r in results:
        score_id = r["score_id"]
        pgs_id = r.get("pgs_id")
        trait = r.get("trait", "Unknown")
        prs = r["prs"]
        pct_info = r["percentile_info"]
        metadata = r.get("metadata", {})

        lines.append(f"### {score_id} — {trait}")
        lines.append("")

        # Metadata table
        lines.append("| Property | Value |")
        lines.append("|----------|-------|")
        lines.append(f"| **Score ID** | {score_id} |")
        if pgs_id and not r.get("curated_demo_panel"):
            lines.append(f"| **PGS Catalog ID** | {pgs_id} |")
        lines.append(f"| **Trait** | {trait} |")
        if r.get("curated_demo_panel"):
            # Issue #356. Stated here as well as in the provenance footer,
            # because a reader who skims takes the table and stops.
            lines.append(
                f"| **Source** | ClawBio curated demo panel "
                f"`{r.get('curated_panel_id') or score_id}`, "
                "NOT a PGS Catalog score |"
            )
            if r.get("legacy_pgs_id"):
                lines.append(
                    f"| **Historical alias** | `{r['legacy_pgs_id']}` "
                    "(compatibility only; not Catalog identity) |"
                )
        if metadata.get("publication"):
            label = ("Loci reference" if r.get("curated_demo_panel")
                     else "Publication")
            lines.append(f"| **{label}** | {metadata['publication']} |")
        lines.append(
            f"| **Variants in score** | {prs['variants_total']} |"
        )
        lines.append(
            f"| **Variants matched** | {prs['variants_used']} |"
        )
        lines.append(
            f"| **Variants missing** | {prs['variants_missing']} "
            "(rsID not in the genotype file) |"
        )
        if prs.get("variants_unscorable"):
            lines.append(
                f"| **Variants not scorable** | "
                f"{prs['variants_unscorable']} (genotype present but not a "
                "call in the variant's alleles) |"
            )
        lines.append(
            f"| **Overlap** | {prs['overlap_fraction'] * 100:.1f}% |"
        )
        lines.append(f"| **Raw PRS** | {prs['raw_score']:.6f} |")
        if pct_info["percentile"] is not None:
            lines.append(
                f"| **Percentile** | {pct_info['percentile']:.1f}% |"
            )
            lines.append(
                f"| **Risk category** | {pct_info['risk_category']} |"
            )
            lines.append(
                f"| **Z-score** | {pct_info['z_score']:.3f} |"
            )
            lines.append(
                f"| **Estimation method** | {pct_info['method']} |"
            )
            lines.append(
                "| **Variants behind the percentile** | "
                f"{pct_info.get('variants_in_distribution', prs['variants_used'])} "
                f"of {prs['variants_total']} |"
            )
            if pct_info.get("reference_population"):
                lines.append(
                    f"| **Reference population** | "
                    f"{pct_info['reference_population']} |"
                )
        else:
            reason = PCT_REASON_TEXT.get(
                pct_info.get("reason"), "no reference distribution available"
            )
            lines.append(f"| **Percentile** | not estimated: {reason} |")
            lines.append("| **Risk category** | not assigned |")
        lines.append("")

        # Variants read but not scored, with the reason. A genotype that
        # could not be read as a dosage used to be scored as if it were a
        # reference homozygote, which is indistinguishable in the output from
        # a real reference homozygote.
        unscorable = [
            v for v in prs["per_variant"] if v["status"] == "unscorable"
        ]
        if unscorable:
            lines.append(
                f"**{len(unscorable)} variant(s) read but not scored:**"
            )
            lines.append("")
            lines.append("| rsID | Genotype | Effect / other allele | Reason |")
            lines.append("|------|----------|-----------------------|--------|")
            for v in unscorable[:20]:
                alleles = v["effect_allele"]
                if v.get("other_allele"):
                    alleles += f" / {v['other_allele']}"
                lines.append(
                    f"| {v['rsid']} | {v['genotype']} | {alleles} | "
                    f"{DOSAGE_REASON_TEXT.get(v['reason'], v['reason'])} |"
                )
            if len(unscorable) > 20:
                lines.append(
                    f"| ... | | | ({len(unscorable) - 20} more) |"
                )
            lines.append("")

        # Variant breakdown (show scored variants, limit to top contributors)
        scored = [
            v for v in prs["per_variant"] if v["status"] == "scored"
        ]
        if scored:
            # Sort by absolute contribution (descending)
            scored_sorted = sorted(
                scored, key=lambda v: abs(v["contribution"]), reverse=True
            )
            show_count = min(len(scored_sorted), 20)
            lines.append(
                f"**Top {show_count} contributing variants** "
                f"(of {len(scored_sorted)} scored):"
            )
            lines.append("")
            lines.append(
                "| rsID | Genotype | Effect Allele | Dosage | Weight | "
                "Contribution |"
            )
            lines.append(
                "|------|----------|---------------|--------|--------|"
                "--------------|"
            )
            for v in scored_sorted[:show_count]:
                lines.append(
                    f"| {v['rsid']} | {v['genotype']} | "
                    f"{v['effect_allele']} | {v['dosage']} | "
                    f"{v['weight']:.4f} | {v['contribution']:.4f} |"
                )
            if len(scored_sorted) > show_count:
                lines.append(
                    f"| ... | | | | | "
                    f"({len(scored_sorted) - show_count} more variants) |"
                )
            lines.append("")
        else:
            lines.append("*No variants from this score were found in your "
                         "genotype file.*")
            lines.append("")

    # ----- Methods -----
    lines.append("---")
    lines.append("")
    lines.append("## Methods")
    lines.append("")
    lines.append(
        "Polygenic Risk Scores (PRS) were calculated as the weighted sum of "
        "effect allele dosages across all available variants:"
    )
    lines.append("")
    lines.append("```")
    lines.append("PRS = sum(effect_weight_i * dosage_i)")
    lines.append("```")
    lines.append("")
    lines.append(
        "Where `dosage_i` is the number of copies (0, 1, or 2) of the effect "
        "allele at variant *i*, and `effect_weight_i` is the log odds ratio "
        "(or beta coefficient) from the original GWAS."
    )
    lines.append("")
    lines.append(
        "Percentile estimates use one of two methods: (1) curated EUR "
        "reference distributions (mean and SD from published cohorts), or "
        "(2) population-level allele frequency estimates from the PGS Catalog "
        "scoring file to compute expected score and variance under "
        "Hardy-Weinberg equilibrium."
    )
    lines.append("")
    # Issue #356: do not assert PGS Catalog provenance for a curated panel.
    # The warning used to reach stdout only, which is the one channel no
    # downstream consumer, and no reader of this file, ever sees.
    if any(r.get("curated_demo_panel") for r in results):
        lines.append(
            "**Scoring files**: ClawBio curated demo panel, NOT a PGS Catalog "
            "score. The loci are established trait associations but the weights "
            "are approximate and are not the published betas. Curated panels "
            "use `CLAWBIO-*` identifiers and filenames; historical PGS accessions "
            "are provenance metadata only. Do not cite these results as a "
            "published PRS. See ClawBio issue #356."
        )
    else:
        lines.append("**Scoring files**: PGS Catalog "
                     "(https://www.pgscatalog.org/)")
    lines.append("")
    lines.append("**Genome build**: " + args.build)
    lines.append("")

    # ----- Limitations -----
    lines.append("## Limitations")
    lines.append("")
    lines.append(
        "- PRS calculated from DTC genotype data typically covers only a "
        "subset of the variants in the full score, reducing predictive power."
    )
    lines.append(
        "- Percentile estimates assume a European (EUR) reference population "
        "unless otherwise noted. PRS accuracy and transferability vary "
        "significantly across ancestries."
    )
    lines.append(
        "- DTC genotype arrays may not include all variants in a PGS, "
        "especially rare variants or indels."
    )
    lines.append(
        "- Risk categories are simplified and do not account for family "
        "history, lifestyle, or environmental factors."
    )
    lines.append("")

    # ----- Disclaimer -----
    lines.append("## Disclaimer")
    lines.append("")
    lines.append(f"*{DISCLAIMER}*")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="GWAS Polygenic Risk Score Calculator (PGS Catalog)"
    )
    parser.add_argument(
        "--input",
        help="Path to 23andMe/AncestryDNA genotype file",
    )
    parser.add_argument(
        "--trait",
        help="Search PGS Catalog by trait name (e.g., 'type 2 diabetes')",
    )
    parser.add_argument(
        "--pgs-id",
        help="Specific PGS Catalog score ID (e.g., PGS000031)",
    )
    parser.add_argument(
        "--panel-id",
        help="Bundled ClawBio curated panel ID (e.g., CLAWBIO-T2D-8)",
    )
    parser.add_argument(
        "--output", "-o",
        help="Output directory for report",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run demo with synthetic patient + curated scores",
    )
    parser.add_argument(
        "--min-overlap",
        type=float,
        default=0.5,
        help="Minimum SNP overlap fraction (default: 0.5)",
    )
    parser.add_argument(
        "--max-variants",
        type=int,
        default=50000,
        help="Skip scores with more variants (default: 50000)",
    )
    parser.add_argument(
        "--build",
        default="GRCh37",
        choices=["GRCh37", "GRCh38"],
        help="Genome build (default: GRCh37)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Skip cache",
    )
    parser.add_argument(
        "--cache-dir",
        default=str(Path.home() / ".clawbio" / "pgs_cache"),
        help="Cache directory (default: ~/.clawbio/pgs_cache/)",
    )

    args = parser.parse_args()

    selectors = [args.demo, args.trait, args.pgs_id, args.panel_id]
    if sum(bool(value) for value in selectors) > 1:
        print(
            "Error: choose exactly one of --demo, --trait, --pgs-id, "
            "or --panel-id"
        )
        sys.exit(1)

    if not any(selectors):
        parser.print_help()
        print(
            "\nError: provide at least one of --demo, --trait, --pgs-id, "
            "or --panel-id"
        )
        sys.exit(1)

    # --min-overlap is a fraction of the scoring file's variants. Outside 0 to
    # 1 it is not a fraction: 2 withholds every score including a fully
    # covered one, and -1 withholds none, both silently.
    if not (0.0 <= args.min_overlap <= 1.0):
        print(
            f"Error: --min-overlap must be a fraction between 0 and 1, "
            f"got {args.min_overlap}"
        )
        sys.exit(1)

    # Validate: --trait and --pgs-id require --input (unless --demo)
    if not args.demo and not args.input:
        parser.print_help()
        print("\nError: --input is required when not using --demo")
        sys.exit(1)

    cache_dir = Path(args.cache_dir)
    use_cache = not args.no_cache
    client = PGSCatalogClient(cache_dir=cache_dir, use_cache=use_cache)

    # -----------------------------------------------------------
    # Step 1: Determine which scoring files to use
    # -----------------------------------------------------------
    scoring_files: list[dict] = []
    # Each entry: {score_id, pgs_id, trait, filepath, metadata}

    if args.demo:
        # Demo mode: use built-in demo patient + curated scores
        demo_patient = SKILL_DIR / "demo_patient_prs.txt"
        if not demo_patient.exists():
            print(f"Error: demo patient file not found at {demo_patient}")
            sys.exit(1)
        args.input = str(demo_patient)

        print("GWAS-PRS: running demo with curated scores (no API calls)")
        print(f"  Demo patient: {demo_patient}")
        print()

        for panel_id, meta in CURATED_SCORES.items():
            fpath = curated_panel_path(panel_id, args.build)
            if not fpath.exists():
                print(f"  WARNING: Scoring file not found for {panel_id}, skipping")
                continue
            scoring_files.append({
                "score_id": panel_id,
                "pgs_id": None,
                "legacy_pgs_id": meta["legacy_pgs_id"],
                "legacy_pgs_compatibility": False,
                "trait": meta["trait"],
                "filepath": fpath,
                "metadata": {
                    "publication": meta.get("publication", ""),
                    "variants_count": meta.get("variants_count", 0),
                },
            })
            print(f"  Loaded curated panel: {panel_id} ({meta['trait']})")

        print()

    elif args.panel_id:
        panel_id = args.panel_id.strip().upper()
        meta = CURATED_SCORES.get(panel_id)
        if meta is None:
            available = ", ".join(sorted(CURATED_SCORES))
            print(
                f"Error: unknown curated panel ID {panel_id!r}. "
                f"Available panels: {available}"
            )
            sys.exit(1)

        filepath = curated_panel_path(panel_id, args.build)
        if not filepath.exists():
            print(f"Error: curated panel file not found: {filepath}")
            sys.exit(1)

        print(f"GWAS-PRS: using curated panel {panel_id}")
        print("  This is an illustrative ClawBio panel, not a PGS Catalog score.")
        print()
        scoring_files.append({
            "score_id": panel_id,
            "pgs_id": None,
            "legacy_pgs_id": meta["legacy_pgs_id"],
            "legacy_pgs_compatibility": False,
            "trait": meta["trait"],
            "filepath": filepath,
            "metadata": {
                "publication": meta.get("publication", ""),
                "variants_count": meta.get("variants_count", 0),
            },
        })

    elif args.pgs_id:
        # Specific PGS ID mode
        pgs_id = args.pgs_id.strip().upper()
        if not pgs_id.startswith("PGS"):
            pgs_id = "PGS" + pgs_id.lstrip("0")

        compat_panel_id = LEGACY_PGS_PANEL_COMPAT.get(pgs_id)
        if compat_panel_id and legacy_alias_enabled():
            meta = CURATED_SCORES[compat_panel_id]
            filepath = curated_panel_path(compat_panel_id, args.build)
            if not filepath.exists():
                print(f"Error: curated panel file not found: {filepath}")
                sys.exit(1)
            print(
                f"GWAS-PRS: benchmark compatibility maps {pgs_id} to "
                f"curated panel {compat_panel_id}"
            )
            print(
                "  WARNING: this is not the PGS Catalog score. Use "
                f"--panel-id {compat_panel_id} for normal curated-panel runs."
            )
            print("  See ClawBio issue #356.")
            print()
            scoring_files.append({
                "score_id": compat_panel_id,
                "pgs_id": pgs_id,
                "legacy_pgs_id": pgs_id,
                "legacy_pgs_compatibility": True,
                "trait": meta["trait"],
                "filepath": filepath,
                "metadata": {
                    "publication": meta.get("publication", ""),
                    "variants_count": meta.get("variants_count", 0),
                },
            })
        else:
            if compat_panel_id:
                explain_legacy_accession(pgs_id, compat_panel_id)
            print(f"GWAS-PRS: fetching score {pgs_id}")
            print()
            local_path = DATA_DIR / f"{pgs_id}_hmPOS_{args.build}.txt"
            local_path_gz = DATA_DIR / f"{pgs_id}_hmPOS_{args.build}.txt.gz"
            for candidate in (local_path, local_path_gz):
                if candidate.exists() and is_curated_demo_panel(candidate):
                    print(
                        f"Error: refusing curated panel at PGS Catalog cache "
                        f"path {candidate}. Use --panel-id instead."
                    )
                    sys.exit(1)

            meta_data = None
            if local_path.exists():
                filepath = local_path
                print(f"  Using pre-downloaded scoring file: {filepath}")
            elif local_path_gz.exists():
                filepath = local_path_gz
                print(f"  Using pre-downloaded scoring file: {filepath}")
            else:
                try:
                    print(f"  Fetching metadata for {pgs_id}...")
                    meta_data = client.get_score_metadata(pgs_id)
                except requests.RequestException as e:
                    print(f"Error: could not fetch {pgs_id}: {e}")
                    if compat_panel_id:
                        print(f"  For the curated panel use --panel-id {compat_panel_id}.")
                    sys.exit(1)

                trait_name = "Unknown"
                trait_efo = meta_data.get("trait_efo", [])
                if trait_efo:
                    trait_name = trait_efo[0].get("label", "Unknown")
                elif meta_data.get("trait_reported"):
                    trait_name = ", ".join(meta_data["trait_reported"])
                variant_count = meta_data.get("variants_number", 0)
                print(f"  Trait: {trait_name}")
                print(f"  Variants: {variant_count}")
                if variant_count > args.max_variants:
                    print(
                        f"  Skipping: {variant_count} variants exceeds "
                        f"--max-variants {args.max_variants}"
                    )
                    sys.exit(0)
                try:
                    filepath = client.download_scoring_file(
                        pgs_id, build=args.build
                    )
                except requests.HTTPError as e:
                    print(f"Error downloading scoring file for {pgs_id}: {e}")
                    sys.exit(1)

            trait = "Unknown"
            publication = ""
            try:
                meta_data = meta_data or client.get_score_metadata(pgs_id)
                trait_efo = meta_data.get("trait_efo", [])
                if trait_efo:
                    trait = trait_efo[0].get("label", "Unknown")
                elif meta_data.get("trait_reported"):
                    trait = ", ".join(meta_data["trait_reported"])
                pub = meta_data.get("publication", {})
                if pub:
                    publication = (
                        f"{pub.get('firstauthor', '')} "
                        f"({pub.get('date_publication', '')}) "
                        f"{pub.get('journal', '')}"
                    )
            except Exception:
                pass
            scoring_files.append({
                "score_id": pgs_id,
                "pgs_id": pgs_id,
                "legacy_pgs_id": None,
                "legacy_pgs_compatibility": False,
                "trait": trait,
                "filepath": filepath,
                "metadata": {"publication": publication},
            })
            print()

    elif args.trait:
        # Trait search mode
        print(f"GWAS-PRS: searching for trait '{args.trait}'")
        print()

        try:
            traits = client.search_traits(args.trait)
        except requests.HTTPError as e:
            print(f"Error searching traits: {e}")
            sys.exit(1)

        if not traits:
            print(f"  No traits found matching '{args.trait}'")
            sys.exit(0)

        # Show matching traits
        print(f"  Found {len(traits)} matching trait(s):")
        for t in traits[:5]:
            pgs_count = len(t.get("associated_pgs_ids", []))
            print(f"    - {t['id']}: {t['label']} ({pgs_count} scores)")
        if len(traits) > 5:
            print(f"    ... and {len(traits) - 5} more")
        print()

        # Use the first (most relevant) trait
        best_trait = traits[0]
        trait_id = best_trait["id"]
        trait_label = best_trait["label"]
        print(f"  Using best match: {trait_id} ({trait_label})")
        print()

        # Search scores for this trait
        try:
            scores = client.search_scores_by_trait(trait_id)
        except requests.HTTPError as e:
            print(f"Error searching scores for {trait_id}: {e}")
            sys.exit(1)

        if not scores:
            print(f"  No PGS scores found for trait {trait_id}")
            sys.exit(0)

        print(f"  Found {len(scores)} score(s) for {trait_label}:")
        for s in scores[:10]:
            sid = s.get("id", "?")
            vcount = s.get("variants_number", "?")
            sname = s.get("name", "")
            print(f"    - {sid}: {sname} ({vcount} variants)")
        if len(scores) > 10:
            print(f"    ... and {len(scores) - 10} more")
        print()

        # Filter by max-variants and download
        for s in scores:
            sid = s.get("id", "")
            vcount = s.get("variants_number", 0)
            if vcount > args.max_variants:
                print(
                    f"  Skipping {sid}: {vcount} variants exceeds "
                    f"--max-variants {args.max_variants}"
                )
                continue

            # Check for pre-downloaded file
            local_path = DATA_DIR / f"{sid}_hmPOS_{args.build}.txt"
            local_path_gz = DATA_DIR / f"{sid}_hmPOS_{args.build}.txt.gz"

            invalid_cache_entry = False
            for candidate in (local_path, local_path_gz):
                if candidate.exists() and is_curated_demo_panel(candidate):
                    print(
                        f"  WARNING: refusing curated panel at PGS Catalog "
                        f"cache path {candidate}; use --panel-id instead."
                    )
                    invalid_cache_entry = True
            if invalid_cache_entry:
                continue

            if local_path.exists():
                filepath = local_path
            elif local_path_gz.exists():
                filepath = local_path_gz
            else:
                try:
                    filepath = client.download_scoring_file(
                        sid, build=args.build
                    )
                except requests.HTTPError as e:
                    print(f"  WARNING: could not download {sid}: {e}")
                    continue

            pub = s.get("publication", {})
            publication = ""
            if pub:
                publication = (
                    f"{pub.get('firstauthor', '')} "
                    f"({pub.get('date_publication', '')}) "
                    f"{pub.get('journal', '')}"
                )

            scoring_files.append({
                "score_id": sid,
                "pgs_id": sid,
                "legacy_pgs_id": None,
                "legacy_pgs_compatibility": False,
                "trait": trait_label,
                "filepath": filepath,
                "metadata": {
                    "publication": publication,
                    "variants_count": vcount,
                },
            })

        if not scoring_files:
            print("  No scores passed filtering. Try increasing --max-variants.")
            sys.exit(0)

        print(f"\n  Will score {len(scoring_files)} PGS score(s)")
        print()

    # -----------------------------------------------------------
    # Step 2: Parse genotype file
    # -----------------------------------------------------------
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}")
        sys.exit(1)

    print(f"Parsing genotype file: {input_path.name}")
    fmt, total_snps, genotype_dict = load_genotypes(input_path)
    print(f"  Format: {fmt}")
    print(f"  Total SNPs parsed: {total_snps:,}")
    print()

    input_info = {
        "filepath": input_path.name,  # reports are shared; full path stays in reproducibility/
        "format": fmt,
        "total_snps": total_snps,
    }

    # -----------------------------------------------------------
    # Step 3: Calculate PRS for each scoring file
    # -----------------------------------------------------------
    all_results: list[dict] = []
    # Scores that were requested and not calculated. They go into the report
    # and result.json, so a withheld score leaves a record outside stdout.
    skipped_scores: list[dict] = []
    # Every scoring file this run evaluated, scored or not, for provenance.
    evaluated_scoring_files: list[dict] = []

    for sf in scoring_files:
        score_id = sf["score_id"]
        pgs_id = sf.get("pgs_id")
        trait = sf["trait"]
        filepath = sf["filepath"]
        metadata = sf["metadata"]

        print(f"Scoring {score_id} ({trait})...")

        # Issue #356: carry the panel marker on the result itself, so every
        # durable artefact can state it. Derived from the file that was
        # actually scored, not from the accession, so it stays true whichever
        # path (--demo, --pgs-id, --trait) selected it.
        curated = is_curated_demo_panel(sf["filepath"])
        curated_meta = CURATED_SCORES.get(score_id, {}) if curated else {}
        identity = {
            "score_id": score_id,
            "pgs_id": pgs_id,
            "trait": trait,
            "curated_demo_panel": curated,
            "curated_panel_id": score_id if curated else None,
            "legacy_pgs_id": curated_meta.get("legacy_pgs_id"),
            "legacy_pgs_compatibility": bool(
                sf.get("legacy_pgs_compatibility")
            ),
            "pgs_catalog_id": (
                curated_meta.get("pgs_catalog_id") if curated else pgs_id
            ),
        }
        evaluated_scoring_files.append({**identity, "filepath": Path(filepath)})

        # Parse scoring file. A non-finite weight or an impossible frequency
        # is refused here rather than scored around: house rule, a bad value
        # in an input file ends the run with the row named, not a traceback
        # and not a confident number.
        try:
            scoring_variants = parse_scoring_file(filepath)
        except ScoringFileError as exc:
            print(f"Error: {exc}")
            sys.exit(1)
        if not scoring_variants:
            print(f"  WARNING: No valid variants in scoring file, skipping")
            skipped_scores.append({
                **identity,
                "reason": SKIP_REASON_NO_VARIANTS,
                "variants_used": 0,
                "variants_total": 0,
                "overlap_fraction": None,
                "min_overlap": args.min_overlap,
            })
            continue

        print(f"  Variants in score: {len(scoring_variants)}")

        # Calculate PRS
        prs = calculate_prs(genotype_dict, scoring_variants)
        print(
            f"  Variants matched: {prs['variants_used']}/{prs['variants_total']} "
            f"({prs['overlap_fraction'] * 100:.1f}%)"
        )
        if prs["variants_unscorable"]:
            print(
                f"  Variants present but not scorable: "
                f"{prs['variants_unscorable']} "
                f"(genotype not a call in the variant's alleles)"
            )

        # Check minimum overlap
        skipped = skipped_score_record(identity, prs, args.min_overlap)
        if skipped is not None:
            print(
                f"  Skipping: overlap {prs['overlap_fraction'] * 100:.1f}% "
                f"below --min-overlap {args.min_overlap * 100:.0f}%"
            )
            skipped_scores.append(skipped)
            continue

        print(f"  Raw PRS: {prs['raw_score']:.6f}")

        # Estimate percentile
        pct_info = estimate_percentile(
            prs["raw_score"], score_id, scoring_variants, prs
        )
        if pct_info["percentile"] is not None:
            print(
                f"  Percentile: {pct_info['percentile']:.1f}% "
                f"({pct_info['risk_category']}) "
                f"[{pct_info['method']}, "
                f"{pct_info['variants_in_distribution']} variants]"
            )
        else:
            print(
                "  Percentile: not estimated — "
                + PCT_REASON_TEXT.get(
                    pct_info.get("reason"), "no reference distribution available"
                )
            )

        all_results.append({
            **identity,
            "prs": prs,
            "percentile_info": pct_info,
            "metadata": metadata,
            "scoring_variants": scoring_variants,
        })
        print()

    # -----------------------------------------------------------
    # Step 4: Generate report
    # -----------------------------------------------------------
    # Strip per_variant from results before report to keep report manageable
    # (the generate_report function accesses prs["per_variant"] directly)

    if all_results:
        report = generate_report(
            all_results, input_info, args, skipped=skipped_scores
        )
    else:
        # Nothing was calculated. The run still exits 0 and writes the same
        # output files as any other run, so a caller can tell "asked and
        # withheld" from a run that never happened.
        print("No scores produced results. Check input file and overlap.")
        report = generate_no_score_report(skipped_scores, input_info, args)

    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Write markdown report
        report_path = output_dir / "prs_report.md"
        report_path.write_text(report)
        print(f"Report written to {report_path}")

        # Write JSON results (without per_variant details for compactness)
        json_results = []
        for r in all_results:
            jr = {
                "score_id": r["score_id"],
                "pgs_id": r["pgs_id"],
                "curated_demo_panel": bool(r["curated_demo_panel"]),
                "curated_panel_id": r["curated_panel_id"],
                "legacy_pgs_id": r["legacy_pgs_id"],
                "legacy_pgs_compatibility": r["legacy_pgs_compatibility"],
                "pgs_catalog_id": r["pgs_catalog_id"],
                "trait": r["trait"],
                "raw_score": r["prs"]["raw_score"],
                "variants_used": r["prs"]["variants_used"],
                "variants_total": r["prs"]["variants_total"],
                "overlap_fraction": r["prs"]["overlap_fraction"],
                "variants_unscorable": r["prs"]["variants_unscorable"],
                "percentile": r["percentile_info"]["percentile"],
                "risk_category": r["percentile_info"]["risk_category"],
                "z_score": r["percentile_info"]["z_score"],
                "method": r["percentile_info"]["method"],
                "variants_in_distribution": r["percentile_info"].get(
                    "variants_in_distribution"
                ),
                "percentile_reason": r["percentile_info"].get("reason"),
                "reference_population": r["percentile_info"].get(
                    "reference_population"
                ),
            }
            json_results.append(jr)

        json_path = output_dir / "prs_results.json"
        # allow_nan=False: NaN and Infinity are not JSON. Nothing non-finite
        # should reach here now that parse_scoring_file refuses a non-finite
        # weight, and this turns a regression into a loud failure rather than
        # a file no strict JSON reader will accept.
        json_path.write_text(
            json.dumps(json_results, indent=2, allow_nan=False)
        )
        print(f"JSON results written to {json_path}")

        # Write per-variant CSV for detailed analysis
        # `reason` is appended rather than inserted, so a reader that indexes
        # the existing eight columns keeps working.
        csv_lines = [
            "score_id,rsid,effect_allele,genotype,dosage,weight,"
            "contribution,status,reason"
        ]
        for r in all_results:
            for v in r["prs"]["per_variant"]:
                gt = v["genotype"] if v["genotype"] else ""
                dosage = str(v["dosage"]) if v["dosage"] is not None else ""
                csv_lines.append(
                    f"{r['score_id']},{v['rsid']},{v['effect_allele']},"
                    f"{gt},{dosage},{v['weight']:.6f},"
                    f"{v['contribution']:.6f},{v['status']},"
                    f"{v.get('reason') or ''}"
                )
        csv_path = output_dir / "prs_variants.csv"
        csv_path.write_text("\n".join(csv_lines) + "\n")
        print(f"Variant details written to {csv_path}")

        # Write standardized result.json envelope
        first = all_results[0] if all_results else {}
        first_pct = first.get("percentile_info", {})
        result_json_path = write_result_json(
            output_dir=output_dir,
            skill="gwas-prs",
            version="0.2.0",
            summary={
                "scores_calculated": len(all_results),
                "scores_skipped": len(skipped_scores),
                "trait": first.get("trait", ""),
                "score_id": first.get("score_id"),
                "pgs_id": first.get("pgs_id"),
                # Issue #356: a consumer reading this envelope, for example
                # profile-report, must be able to tell a curated panel from a
                # PGS Catalog score without reading our stdout. With no
                # calculated score there is no panel to describe, so these
                # are null rather than a false that reads as "not curated";
                # data.skipped_scores carries each skipped score's identity.
                "curated_demo_panel": (
                    bool(first.get("curated_demo_panel")) if all_results else None
                ),
                "curated_panel_id": first.get("curated_panel_id"),
                "legacy_pgs_id": first.get("legacy_pgs_id"),
                "legacy_pgs_compatibility": (
                    first.get("legacy_pgs_compatibility", False)
                    if all_results
                    else None
                ),
                "pgs_catalog_id": first.get("pgs_catalog_id"),
                "raw_score": first.get("prs", {}).get("raw_score"),
                "percentile": first_pct.get("percentile"),
                "risk_category": first_pct.get("risk_category"),
                "percentile_reason": first_pct.get("reason"),
                "variants_in_distribution": first_pct.get(
                    "variants_in_distribution"
                ),
                "variants_unscorable": first.get("prs", {}).get(
                    "variants_unscorable"
                ),
                "overlap_fraction": first.get("prs", {}).get("overlap_fraction"),
            },
            data={
                "input_info": input_info,
                "results": json_results,
                "skipped_scores": skipped_scores,
            },
            input_checksum=sha256_hex(str(input_path)) if input_path.exists() else "",
        )
        print(f"Result envelope written to {result_json_path}")

        reproducibility_paths = create_reproducibility_bundle(
            output_dir=output_dir,
            input_path=input_path,
            input_info=input_info,
            scoring_files=evaluated_scoring_files,
            args=args,
            output_paths=[report_path, json_path, csv_path, result_json_path],
        )
        print(
            "Reproducibility bundle written to "
            f"{reproducibility_paths['commands'].parent}"
        )

        print(f"\nFull output in {output_dir}/")
    else:
        # Print report to stdout
        print()
        print(report)

    # Print final summary
    print()
    print("=" * 60)
    print("PRS SUMMARY")
    print("=" * 60)
    if not all_results:
        print("  No polygenic risk score was calculated.")
    for r in all_results:
        pct = r["percentile_info"]
        pct_str = (
            f"{pct['percentile']:.1f}% ({pct['risk_category']})"
            if pct["percentile"] is not None
            else f"not estimated ({pct.get('reason')})"
        )
        print(
            f"  {r['score_id']:16s} {r['trait']:<30s} "
            f"Score: {r['prs']['raw_score']:.4f}  "
            f"Percentile: {pct_str}"
        )
    print()
    print(DISCLAIMER)


if __name__ == "__main__":
    main()
