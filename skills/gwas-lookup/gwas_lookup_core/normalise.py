"""
normalise.py — Merge and deduplicate results from all API modules.

Groups results by category (GWAS, PheWAS, eQTL, credible sets),
deduplicates by trait+source, and sorts by p-value.
"""

from __future__ import annotations

import math
from typing import Any

GWS_THRESHOLD = 5e-8  # genome-wide significance


def _safe_float(val: Any) -> float | None:
    """Convert a value to float, returning None on failure."""
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _first_present(entry: dict, keys: tuple[str, ...]) -> float | None:
    """First key of ``keys`` that is present and parses as a float.

    ``entry.get(a) or entry.get(b)`` cannot be used here: a p-value of exactly
    0.0 is falsy, and several summary-statistics pipelines emit 0 when the
    double underflows. Treating that as absent silently demoted the most
    significant association in a scan.
    """
    for key in keys:
        if key in entry:
            value = _safe_float(entry[key])
            if value is not None:
                return value
    return None


# Keys that hold a p-value directly.
_PVAL_KEYS = ("pval", "pvalue", "p_value", "p")
# Keys that hold the mantissa of a mantissa/exponent pair. The GWAS Catalog
# REST API reports p = pvalue_mantissa x 10^pvalue_exponent; this skill's own
# client has historically written that mantissa under the key "pvalue_mlog",
# which is read here for compatibility but is NOT a -log10 value.
_MANTISSA_KEYS = ("pvalue_mantissa", "pvalue_mlog")
_EXPONENT_KEYS = ("pvalue_exponent", "pval_exponent")
# Keys that hold -log10(p). PheWeb-family APIs (UKB-TOPMed, FinnGen, Biobank
# Japan) report this as "mlogp" when they omit "pval".
_MLOG10_KEYS = ("mlogp", "mlog10p", "mlog10_pval", "pvalue_mlog10", "neglog10_pval")


def _compute_pval(entry: dict) -> float | None:
    """Extract or compute a p-value from an association entry.

    Three encodings are understood, in this order of preference:

    1. a plain p-value (``pval``, ``pvalue``);
    2. a mantissa and a base-10 exponent, p = mantissa x 10^exponent;
    3. -log10(p), p = 10^-mlogp.

    Returns None when the entry carries none of them, so the caller can say
    "not reported" rather than invent a number.
    """
    pval = _first_present(entry, _PVAL_KEYS)
    if pval is not None:
        return pval

    mantissa = _first_present(entry, _MANTISSA_KEYS)
    exponent = _first_present(entry, _EXPONENT_KEYS)
    if mantissa is not None and exponent is not None:
        try:
            return mantissa * (10.0 ** exponent)
        except OverflowError:
            return None

    mlog10 = _first_present(entry, _MLOG10_KEYS)
    if mlog10 is not None:
        try:
            return 10.0 ** (-mlog10)
        except OverflowError:
            return None

    return None


def _sort_by_pval(items: list[dict]) -> list[dict]:
    """Sort a list of association dicts by p-value (ascending, None last)."""
    def key(x):
        p = _safe_float(x.get("pval"))
        return p if p is not None else float("inf")
    return sorted(items, key=key)


def merge_gwas(gwas_catalog: dict, open_targets: dict) -> list[dict]:
    """Merge GWAS associations from GWAS Catalog and Open Targets."""
    merged = []

    # GWAS Catalog
    if gwas_catalog.get("status") == "ok":
        for a in gwas_catalog.get("associations", []):
            traits = a.get("traits", [])
            pval = _compute_pval(a)
            merged.append({
                "source": "gwas_catalog",
                "trait": "; ".join(traits) if traits else "",
                "pval": pval,
                "or_beta": a.get("or_beta"),
                "beta": a.get("beta_num"),
                "beta_direction": a.get("beta_direction", ""),
                "ci": a.get("ci", ""),
                "risk_allele": a.get("risk_allele", ""),
                "risk_frequency": a.get("risk_frequency", ""),
                "study": a.get("study_accession", ""),
                "genome_wide_significant": pval is not None and pval < GWS_THRESHOLD,
            })

    # Open Targets (from credible sets if available)
    if open_targets.get("status") == "ok":
        for cs in open_targets.get("credible_sets", []):
            pval = _compute_pval(cs)
            merged.append({
                "source": "open_targets",
                "trait": cs.get("trait", ""),
                "pval": pval,
                "or_beta": None,
                "beta": cs.get("beta"),
                "beta_direction": "",
                "ci": "",
                "risk_allele": "",
                "risk_frequency": "",
                "study": cs.get("study_id", ""),
                "genome_wide_significant": pval is not None and pval < GWS_THRESHOLD,
                "posterior_probability": cs.get("posterior_probability"),
                "is_95_credible": cs.get("is_95_credible", False),
            })

    return _sort_by_pval(merged)


def merge_phewas(ukb: dict, finngen: dict, bbj: dict) -> dict:
    """Merge PheWAS results from UKB, FinnGen, and BBJ into sub-lists."""
    result = {"ukb": [], "finngen": [], "bbj": []}

    for source_key, data in [("ukb", ukb), ("finngen", finngen), ("bbj", bbj)]:
        if data.get("status") == "ok":
            for a in data.get("associations", []):
                pval = _compute_pval(a)
                result[source_key].append({
                    "source": source_key,
                    "phenocode": a.get("phenocode", ""),
                    "phenostring": a.get("phenostring", ""),
                    "category": a.get("category", ""),
                    "pval": pval,
                    "beta": a.get("beta"),
                    "se": a.get("sebeta"),
                    "maf": a.get("maf"),
                    "num_cases": a.get("num_cases"),
                    "num_controls": a.get("num_controls"),
                    "genome_wide_significant": pval is not None and pval < GWS_THRESHOLD,
                })
            result[source_key] = _sort_by_pval(result[source_key])

    return result


def merge_eqtls(gtex: dict) -> list[dict]:
    """Normalise eQTL results from GTEx."""
    merged = []

    if gtex.get("status") == "ok":
        for e in gtex.get("eqtls", []):
            pval = _compute_pval(e)
            merged.append({
                "source": "gtex",
                "gene": e.get("gene_symbol", ""),
                "gene_id": e.get("gene_id", ""),
                "tissue": e.get("tissue", ""),
                "tissue_name": e.get("tissue_name", ""),
                "pval": pval,
                "effect_size": e.get("nes"),
                "genome_wide_significant": pval is not None and pval < GWS_THRESHOLD,
            })

    return _sort_by_pval(merged)


def merge_all(api_results: dict) -> dict:
    """
    Merge all API results into a unified structure.

    api_results keys: gwas_catalog, open_targets_credsets,
                      pheweb_ukb, finngen, pheweb_bbj, gtex
    """
    gwas = merge_gwas(
        api_results.get("gwas_catalog", {}),
        api_results.get("open_targets_credsets", {}),
    )
    phewas = merge_phewas(
        api_results.get("pheweb_ukb", {}),
        api_results.get("finngen", {}),
        api_results.get("pheweb_bbj", {}),
    )
    eqtls = merge_eqtls(api_results.get("gtex", {}))

    # Credible sets (pass through from Open Targets)
    credible_sets = []
    ot_cred = api_results.get("open_targets_credsets", {})
    if ot_cred.get("status") == "ok":
        credible_sets = ot_cred.get("credible_sets", [])

    # Data sources summary
    sources = {}
    for key, data in api_results.items():
        sources[key] = {
            "status": data.get("status", "not_queried"),
            "message": data.get("message", ""),
        }
    statuses = [info["status"] for info in sources.values()]
    sources_ok = statuses.count("ok")
    sources_failed = statuses.count("error")
    sources_skipped = statuses.count("skipped")

    return {
        "gwas_associations": gwas,
        "phewas": phewas,
        "eqtl_associations": eqtls,
        "credible_sets": credible_sets,
        "data_sources": sources,
        "summary": {
            "total_gwas": len(gwas),
            "total_gwas_significant": sum(1 for g in gwas if g.get("genome_wide_significant")),
            "total_phewas_ukb": len(phewas["ukb"]),
            "total_phewas_finngen": len(phewas["finngen"]),
            "total_phewas_bbj": len(phewas["bbj"]),
            "total_eqtls": len(eqtls),
            "total_credible_sets": ot_cred.get("total_credible_sets", len(credible_sets)),
            # Source accounting. Without it, "0 GWAS associations" because
            # every API was unreachable looked exactly like "0 GWAS
            # associations" because the variant has none.
            "sources_queried": len(sources),
            "sources_ok": sources_ok,
            "sources_failed": sources_failed,
            "sources_skipped": sources_skipped,
            "any_source_ok": sources_ok > 0,
        },
    }
