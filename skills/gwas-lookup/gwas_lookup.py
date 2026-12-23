#!/usr/bin/env python3
"""
GWAS Lookup — Federated variant query across 9 genomic databases.

Inspired by Sasha Gusev's GWAS Lookup (https://sashagusev.github.io/gwas_lookup/).
Queries Ensembl, GWAS Catalog, Open Targets, UKB-TOPMed PheWeb, FinnGen,
Biobank Japan PheWeb, GTEx, EBI eQTL Catalogue, and LocusZoom PortalDev
for a single rsID.

Usage:
    python gwas_lookup.py --rsid rs3798220 --output results/
    python gwas_lookup.py --demo --output /tmp/gwas_demo
    python gwas_lookup.py --rsid rs429358 --skip gtex,bbj --output results/
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Shared library imports
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.report import write_result_json, DISCLAIMER

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEMO_RSID = "rs3798220"
SKILL_DIR = Path(__file__).resolve().parent
DEMO_DATA_PATH = SKILL_DIR / "data" / "demo_rs3798220.json"
SKILL_VERSION = "0.3.0"

DEFAULT_CACHE_DIR = Path.home() / ".clawbio" / "gwas_lookup_cache"
MAX_WORKERS = 8

ALL_API_NAMES = [
    "gwas_catalog", "open_targets_credsets",
    "pheweb_ukb", "finngen", "pheweb_bbj",
    "gtex",
]

SKIP_ALIASES = {
    "gwas": "gwas_catalog",
    "ot": "open_targets_credsets",
    "ukb": "pheweb_ukb",
    "bbj": "pheweb_bbj",
}

# dbSNP reference SNP identifiers are "rs" followed by one or more digits.
RSID_RE = re.compile(r"^rs[0-9]+$", re.IGNORECASE)


class InputError(ValueError):
    """A user-supplied argument the skill refuses to act on."""


def validate_rsid(rsid: str) -> str:
    """Return the canonical lower-case rsID, or raise InputError.

    The rsID is interpolated into the Ensembl URL path and every downstream
    query is built from whatever comes back, so anything that is not an rsID is
    refused here rather than turned into a confident report about nothing.
    """
    value = (rsid or "").strip()
    if not RSID_RE.match(value):
        raise InputError(
            f"{value!r} is not an rsID. Expected 'rs' followed by digits, e.g. rs3798220."
        )
    return value.lower()


def resolve_skip_names(raw: str) -> list[str]:
    """Expand --skip names and aliases, refusing anything unrecognised.

    An unknown name used to be accepted silently and then listed in the report's
    Data Sources table as a skipped source, so a typo ("gtexx") read as "GTEx
    was skipped" while GTEx had in fact been queried.
    """
    names = [part.strip() for part in (raw or "").split(",") if part.strip()]
    resolved: list[str] = []
    unknown: list[str] = []
    for name in names:
        key = SKIP_ALIASES.get(name.lower(), name.lower())
        if key in API_DISPATCHERS:
            resolved.append(key)
        else:
            unknown.append(name)
    if unknown:
        known = sorted(set(ALL_API_NAMES) | set(SKIP_ALIASES))
        raise InputError(
            f"unknown --skip name(s): {', '.join(unknown)}. "
            f"Known names: {', '.join(known)}."
        )
    return sorted(set(resolved))


def load_bundle(path: Path) -> dict:
    """Load a saved lookup bundle for --input / --demo replay."""
    try:
        payload = json.loads(path.read_text())
    except FileNotFoundError:
        raise InputError(f"input file not found: {path}")
    except json.JSONDecodeError as exc:
        raise InputError(f"input file is not valid JSON: {path} ({exc})")
    if not isinstance(payload, dict) or "variant" not in payload or "api_results" not in payload:
        raise InputError(
            f"{path} is not a gwas-lookup bundle: expected top-level 'variant' and "
            "'api_results' keys (see raw_results.json from a previous run)."
        )
    return payload


# ---------------------------------------------------------------------------
# API dispatch
# ---------------------------------------------------------------------------


def _fetch_gwas_catalog(rsid, variant, cache_dir, use_cache, max_hits):
    from gwas_lookup_api.gwas_catalog import get_associations
    return "gwas_catalog", get_associations(rsid, max_hits=max_hits, cache_dir=cache_dir, use_cache=use_cache)


def _fetch_open_targets_credsets(rsid, variant, cache_dir, use_cache, max_hits):
    from gwas_lookup_api.open_targets import get_credible_sets
    chr_val = variant.get("chr", "")
    pos = variant.get("pos_grch38")
    ref = variant.get("ref", "")
    alt = variant.get("alt", "")
    if not all([chr_val, pos, ref, alt]):
        return "open_targets_credsets", {"source": "open_targets_credsets", "status": "skipped", "message": "Missing coordinates"}
    return "open_targets_credsets", get_credible_sets(chr_val, pos, ref, alt, cache_dir=cache_dir, use_cache=use_cache)


def _fetch_pheweb_ukb(rsid, variant, cache_dir, use_cache, max_hits):
    from gwas_lookup_api.pheweb_ukb import get_phewas
    chr_val = variant.get("chr", "")
    pos = variant.get("pos_grch38")
    ref = variant.get("ref", "")
    alt = variant.get("alt", "")
    if not all([chr_val, pos, ref, alt]):
        return "pheweb_ukb", {"source": "pheweb_ukb", "status": "skipped", "message": "Missing coordinates"}
    return "pheweb_ukb", get_phewas(chr_val, pos, ref, alt, cache_dir=cache_dir, use_cache=use_cache)


def _fetch_finngen(rsid, variant, cache_dir, use_cache, max_hits):
    from gwas_lookup_api.finngen import get_phewas
    chr_val = variant.get("chr", "")
    pos = variant.get("pos_grch38")
    ref = variant.get("ref", "")
    alt = variant.get("alt", "")
    if not all([chr_val, pos, ref, alt]):
        return "finngen", {"source": "finngen", "status": "skipped", "message": "Missing coordinates"}
    return "finngen", get_phewas(chr_val, pos, ref, alt, cache_dir=cache_dir, use_cache=use_cache)


def _fetch_pheweb_bbj(rsid, variant, cache_dir, use_cache, max_hits):
    from gwas_lookup_api.pheweb_bbj import get_phewas
    chr_val = variant.get("chr", "")
    pos_37 = variant.get("pos_grch37")
    ref = variant.get("ref", "")
    alt = variant.get("alt", "")
    if not all([chr_val, pos_37, ref, alt]):
        return "pheweb_bbj", {"source": "pheweb_bbj", "status": "skipped", "message": "Missing GRCh37 coordinates"}
    return "pheweb_bbj", get_phewas(chr_val, pos_37, ref, alt, cache_dir=cache_dir, use_cache=use_cache)


def _fetch_gtex(rsid, variant, cache_dir, use_cache, max_hits):
    from gwas_lookup_api.gtex import get_eqtls
    chr_val = variant.get("chr", "")
    pos = variant.get("pos_grch38")
    ref = variant.get("ref", "")
    alt = variant.get("alt", "")
    if not all([chr_val, pos, ref, alt]):
        return "gtex", {"source": "gtex", "status": "skipped", "message": "Missing coordinates"}
    return "gtex", get_eqtls(chr_val, pos, ref, alt, cache_dir=cache_dir, use_cache=use_cache)


API_DISPATCHERS = {
    "gwas_catalog": _fetch_gwas_catalog,
    "open_targets_credsets": _fetch_open_targets_credsets,
    "pheweb_ukb": _fetch_pheweb_ukb,
    "finngen": _fetch_finngen,
    "pheweb_bbj": _fetch_pheweb_bbj,
    "gtex": _fetch_gtex,
}


# ---------------------------------------------------------------------------
# Main lookup
# ---------------------------------------------------------------------------


def _reproduce_command(rsid, output_dir, skip_apis, max_hits, make_figures, use_cache,
                       demo, input_path=None):
    """The CLI call that reproduces this run, run from the ClawBio repo root."""
    args = ["python", "skills/gwas-lookup/gwas_lookup.py"]
    if input_path is not None:
        args += ["--input", str(input_path)]
    elif demo:
        args += ["--demo"]
    else:
        args += ["--rsid", rsid]
    if skip_apis:
        args += ["--skip", ",".join(skip_apis)]
    if max_hits != 100:
        args += ["--max-hits", str(max_hits)]
    if not make_figures:
        args.append("--no-figures")
    if not use_cache:
        args.append("--no-cache")
    args += ["--output", str(output_dir.resolve())]
    return "# Run from the ClawBio repo root\n" + shlex.join(args)


def run_lookup(
    rsid: str,
    output_dir: Path,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    use_cache: bool = True,
    skip_apis: list[str] | None = None,
    max_hits: int = 100,
    make_figures: bool = True,
    demo_data: dict | None = None,
    input_path: Path | None = None,
) -> dict:
    """
    Run the full GWAS lookup pipeline for one rsID.

    Returns the merged results dict.
    """
    from gwas_lookup_core.resolve import resolve_variant
    from gwas_lookup_core.normalise import merge_all
    from gwas_lookup_core.report import generate_markdown, write_tables, generate_figures, write_reproducibility

    skip_set = set(skip_apis or [])
    # Normalize skip aliases
    skip_set = {SKIP_ALIASES.get(s, s) for s in skip_set}

    output_dir.mkdir(parents=True, exist_ok=True)

    # --- Step 1: Resolve variant ---
    if demo_data:
        variant = demo_data.get("variant", {})
        print(f"  Using pre-fetched demo data for {rsid}")
    else:
        print(f"  Resolving variant {rsid} via Ensembl...")
        variant = resolve_variant(rsid, cache_dir=cache_dir, use_cache=use_cache)

    chr_val = variant.get("chr", "?")
    pos_38 = variant.get("pos_grch38", "?")
    print(f"  Resolved: chr{chr_val}:{pos_38} ({variant.get('allele_string', '?')})")
    print(f"  Consequence: {variant.get('most_severe_consequence', '?')}")
    print()

    # --- Step 2: Parallel API queries ---
    if demo_data:
        api_results = demo_data.get("api_results", {})
        print(f"  Loaded {len(api_results)} pre-fetched API results")
    else:
        api_results = {}
        dispatchers_to_run = {
            name: fn for name, fn in API_DISPATCHERS.items()
            if name not in skip_set
        }

        print(f"  Querying {len(dispatchers_to_run)} APIs in parallel...")
        t0 = time.time()

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {}
            for name, fn in dispatchers_to_run.items():
                future = executor.submit(fn, rsid, variant, cache_dir, use_cache, max_hits)
                futures[future] = name

            for future in as_completed(futures):
                name = futures[future]
                try:
                    result_name, result_data = future.result()
                    api_results[result_name] = result_data
                    status = result_data.get("status", "unknown")
                    print(f"    {result_name}: {status}")
                except Exception as e:
                    api_results[name] = {"source": name, "status": "error", "message": str(e)}
                    print(f"    {name}: ERROR — {e}")

        elapsed = time.time() - t0
        print(f"  All APIs queried in {elapsed:.1f}s")

    # Mark skipped APIs
    for name in skip_set:
        if name not in api_results:
            api_results[name] = {"source": name, "status": "skipped", "message": "Skipped by user"}

    failed = {
        name: result.get("message", "")
        for name, result in api_results.items()
        if result.get("status") == "error"
    }
    if failed:
        print(f"  WARNING: {len(failed)} source(s) failed; the report omits their data:")
        for name, message in failed.items():
            print(f"    {name}: {message[:200]}")

    print()

    # --- Step 3: Merge results ---
    print("  Merging and normalising results...")
    merged = merge_all(api_results)
    summary = merged.get("summary", {})
    print(f"    GWAS: {summary.get('total_gwas', 0)} associations "
          f"({summary.get('total_gwas_significant', 0)} GWS)")
    print(f"    PheWAS: UKB={summary.get('total_phewas_ukb', 0)}, "
          f"FinnGen={summary.get('total_phewas_finngen', 0)}, "
          f"BBJ={summary.get('total_phewas_bbj', 0)}")
    print(f"    eQTLs: {summary.get('total_eqtls', 0)}")
    print(f"    Credible sets: {summary.get('total_credible_sets', 0)}")
    print()

    # --- Step 4: Generate outputs ---
    print("  Writing report...")
    replay_note = None
    if demo_data is not None:
        replay_note = input_path.name if input_path is not None else DEMO_DATA_PATH.name
    report_md = generate_markdown(variant, merged, replay_note=replay_note)
    (output_dir / "report.md").write_text(report_md)

    print("  Writing CSV tables...")
    write_tables(output_dir, merged)

    if make_figures:
        print("  Generating figures...")
        generate_figures(output_dir, merged, variant)

    # Save raw JSON for debugging
    raw_path = output_dir / "raw_results.json"
    raw_path.write_text(json.dumps({
        "variant": variant,
        "api_results": api_results,
        "merged": merged,
    }, indent=2, default=str))

    # Write standardised result.json envelope
    print("  Writing result.json...")
    any_source_ok = bool(summary.get("any_source_ok", False))
    # "ok" only when nothing failed: a run that lost a source is "partial", so a
    # downstream script does not read a complete success from an incomplete run.
    if not any_source_ok:
        run_status = "error"
    elif summary.get("sources_failed", 0):
        run_status = "partial"
    else:
        run_status = "ok"
    write_result_json(
        output_dir=output_dir,
        skill="gwas-lookup",
        version=SKILL_VERSION,
        status=run_status,
        ok=any_source_ok,
        summary={
            "rsid": rsid,
            "sources_ok": summary.get("sources_ok", 0),
            "sources_queried": summary.get("sources_queried", 0),
            "any_source_ok": any_source_ok,
            "chr": chr_val,
            "pos_grch38": pos_38,
            "total_gwas": summary.get("total_gwas", 0),
            "total_gwas_significant": summary.get("total_gwas_significant", 0),
            "total_phewas_ukb": summary.get("total_phewas_ukb", 0),
            "total_phewas_finngen": summary.get("total_phewas_finngen", 0),
            "total_phewas_bbj": summary.get("total_phewas_bbj", 0),
            "total_eqtls": summary.get("total_eqtls", 0),
            "total_credible_sets": summary.get("total_credible_sets", 0),
            "apis_queried": len(api_results),
            "apis_skipped": len(skip_set),
            "apis_failed": failed,
        },
        data={
            "variant": variant,
            "merged": merged,
        },
    )

    print("  Writing reproducibility bundle...")
    write_reproducibility(
        output_dir,
        _reproduce_command(rsid, output_dir, sorted(skip_set), max_hits,
                           make_figures, use_cache,
                           demo=demo_data is not None and input_path is None,
                           input_path=input_path),
        sorted(skip_set),
    )

    print(f"\n  Report: {output_dir / 'report.md'}")
    print(f"  Full output: {output_dir}/")
    print(f"\n  {DISCLAIMER}")

    return merged


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="GWAS Lookup — federated variant query across genomic databases"
    )
    parser.add_argument("--rsid", help="rsID to look up (e.g., rs3798220)")
    parser.add_argument("--demo", action="store_true",
                        help=f"Run with the pre-fetched bundle for {DEMO_RSID} (no network)")
    parser.add_argument("--input", help="Replay a saved bundle (raw_results.json from a previous run)")
    parser.add_argument("--output", "-o", required=True, help="Output directory")
    parser.add_argument("--skip", default="", help="Comma-separated API names to skip (e.g., gtex,bbj)")
    parser.add_argument("--no-figures", action="store_true", help="Skip matplotlib figures")
    parser.add_argument("--no-cache", action="store_true", help="Bypass local cache")
    parser.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR), help="Cache directory")
    parser.add_argument("--max-hits", type=int, default=100, help="Max GWAS associations (default: 100)")

    args = parser.parse_args(argv)

    try:
        if not args.rsid and not args.demo and not args.input:
            raise InputError("provide --rsid, --demo or --input.")

        skip_apis = resolve_skip_names(args.skip)

        # --- Replay modes -------------------------------------------------
        bundle = None
        if args.input:
            bundle = load_bundle(Path(args.input))
            bundle_rsid = bundle.get("variant", {}).get("rsid", "")
            if args.rsid and validate_rsid(args.rsid) != str(bundle_rsid).lower():
                raise InputError(
                    f"--input holds a bundle for {bundle_rsid}, but --rsid is "
                    f"{args.rsid}. Re-run without --rsid, or supply the matching bundle."
                )
            rsid = str(bundle_rsid) or (validate_rsid(args.rsid) if args.rsid else "")
            if not rsid:
                raise InputError(f"{args.input} has no variant.rsid; cannot label the report.")
        elif args.demo:
            # The demo bundle holds one variant. Labelling its contents with a
            # different rsID produced a complete, confident report about the
            # wrong variant.
            if args.rsid and validate_rsid(args.rsid) != DEMO_RSID:
                raise InputError(
                    f"--demo replays the pre-fetched bundle for {DEMO_RSID}; it holds no "
                    f"data for {args.rsid}. Drop --rsid to see the demo, or drop --demo "
                    f"to query {args.rsid} live."
                )
            rsid = DEMO_RSID
            if not DEMO_DATA_PATH.exists():
                raise InputError(f"demo bundle missing at {DEMO_DATA_PATH}")
            bundle = load_bundle(DEMO_DATA_PATH)
        else:
            rsid = validate_rsid(args.rsid)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    output_dir = Path(args.output)

    print(f"GWAS Lookup: {rsid}")
    print("=" * 60)
    print()
    if bundle is not None:
        source = "demo bundle" if args.demo and not args.input else Path(args.input).name
        print(f"  Replay mode: no network requests are made ({source})")
        print()

    try:
        run_lookup(
            rsid=rsid,
            output_dir=output_dir,
            cache_dir=Path(args.cache_dir),
            use_cache=not args.no_cache,
            skip_apis=skip_apis,
            max_hits=args.max_hits,
            make_figures=not args.no_figures,
            demo_data=bundle,
            input_path=Path(args.input) if args.input else None,
        )
    except OSError as exc:
        print(f"error: could not write to {output_dir}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
