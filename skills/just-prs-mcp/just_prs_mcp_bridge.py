#!/usr/bin/env python3
"""ClawBio bridge to a pinned local just-prs MCP server."""

from __future__ import annotations

import asyncio
import csv
import gzip
import json
import math
import os
import re
import shlex
import shutil
import sys
from datetime import date
from importlib.metadata import version as distribution_version
from pathlib import Path
from statistics import mean
from typing import Any, Protocol

import typer

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.checksums import sha256_file  # noqa: E402
from clawbio.common.report import (  # noqa: E402
    Dataset,
    generate_report_footer,
    generate_report_header,
    write_result_json,
)
from clawbio.common.reproducibility import (  # noqa: E402
    CLAWBIO_ROOT_SEARCH,
    write_checksums,
    write_commands_sh,
    write_environment_yml,
    ReproShell,
)
from clawbio.common.textio import write_text_lf  # noqa: E402
from mcp_client import JustPrsMcpClient, McpCallError  # noqa: E402

SKILL_NAME = "just-prs-mcp"
SKILL_VERSION = "0.2.0"
JUST_PRS_MCP_VERSION = "0.3.1"
# just-prs-mcp 0.3.1 asks for "fastmcp[tasks]>=3.4.2" with no upper bound, and exits
# at start-up under fastmcp 4 ("Task-enabled tools ... require the tasks extension").
_SERVER_FASTMCP = "fastmcp[tasks]>=3.4.2,<4"
# The engine calls a percentile reliable from 20% of the effect weight upwards
# (just_prs.prs_catalog.MIN_RELIABLE_WEIGHT_MASS_COVERAGE), although its own field text
# says 90%. Unmatched weight adds nothing to the score, so the result is compared with a
# distribution it does not belong to. 90% is also the floor used by prs-abstain and wgs-prs.
MIN_WEIGHT_COVERAGE = 0.90
_CHR1_LENGTH = {"249250621": "GRCh37", "248956422": "GRCh38"}
_PGS_ID = re.compile(r"PGS\d{6}")
_SKILL_DIR = Path(__file__).resolve().parent
_DEMO_REPORT = _SKILL_DIR / "tests" / "fixtures" / "demo_trait_report.json"
_DEMO_VCF = _SKILL_DIR / "examples" / "demo_patient.vcf"
_SUPERPOPULATIONS = {"AFR", "AMR", "EAS", "EUR", "SAS", "AUTO"}
_DEFAULT_SUPERPOPULATION = "EUR"
_CHILD_ENV_ALLOWLIST = {
    "PATH",
    "HOME",
    "USER",
    "LOGNAME",
    "TMPDIR",
    "TEMP",
    "TMP",
    "XDG_CACHE_HOME",
    "XDG_DATA_HOME",
    "LANG",
    "LC_ALL",
    "SYSTEMROOT",
    "WINDIR",
    "COMSPEC",
    "PATHEXT",
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
    "REQUESTS_CA_BUNDLE",
    "CURL_CA_BUNDLE",
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "NO_PROXY",
    "http_proxy",
    "https_proxy",
    "no_proxy",
    "UV_CACHE_DIR",
    "UV_OFFLINE",
    "UV_NATIVE_TLS",
    "UV_HTTP_TIMEOUT",
    "UV_HTTP_RETRIES",
    "PRS_CACHE_DIR",
    "PRS_DUCKDB_MEMORY_LIMIT",
    "PRS_MCP_CACHE_DIR",
    "PRS_MCP_DEFAULT_GENOME_BUILD",
    "PRS_MCP_DUCKDB_MEMORY_LIMIT",
    "PRS_MCP_LOG_LEVEL",
}


class ToolClient(Protocol):
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any: ...


class AmbiguousTraitError(ValueError):
    """Trait search returned multiple plausible ontology records."""


SUPERPOPULATION_HELP = (
    "1000 Genomes reference panel: AFR/AMR/EAS/EUR/SAS, or AUTO to let the engine "
    "estimate the sample's ancestry group from its genotypes. AUTO does not use the "
    "population a PGS model was developed in, and falls back to EUR (with a warning) "
    "when no estimate can be made. Defaults to EUR with a visible warning when omitted."
)


def normalize_superpopulation(value: str | None) -> tuple[str, bool]:
    """Resolve ancestry choice; omitted values default to EUR with disclosure."""
    if value is None or not str(value).strip():
        return _DEFAULT_SUPERPOPULATION, True
    resolved = str(value).strip().upper()
    if resolved not in _SUPERPOPULATIONS:
        raise ValueError(
            "--superpopulation must be AFR, AMR, EAS, EUR, SAS, or AUTO."
        )
    return resolved, False


def emit_superpopulation_default_warning(superpopulation: str) -> None:
    """Warn on stderr when EUR was applied because ancestry was omitted."""
    typer.echo(
        "WARNING: --superpopulation was omitted, so percentiles and absolute-risk "
        f"figures use the {_DEFAULT_SUPERPOPULATION} reference panel by default. "
        "Pass --superpopulation explicitly (AFR/AMR/EAS/EUR/SAS) or AUTO to avoid "
        f"silent {superpopulation}-referenced interpretation.",
        err=True,
    )


def server_command() -> list[str]:
    """Return the reproducibly pinned local stdio server command."""
    return [
        "uvx",
        "--with",
        _SERVER_FASTMCP,
        f"just-prs-mcp@{JUST_PRS_MCP_VERSION}",
        "stdio",
        "--mode",
        "essentials",
    ]


def server_environment() -> dict[str, str]:
    """Return the minimum child environment without forwarding unrelated secrets."""
    environment = {
        name: value for name, value in os.environ.items() if name in _CHILD_ENV_ALLOWLIST
    }
    environment["PRS_MCP_MODE"] = "essentials"
    return environment


def resolve_trait(term: str, matches: list[dict[str, Any]]) -> str:
    """Resolve one unambiguous trait search result to its ontology ID."""
    if not matches:
        raise ValueError(f"No PGS Catalog trait matched '{term}'.")

    normalized = term.strip().casefold()
    exact = [
        match
        for match in matches
        if normalized
        in {
            str(match.get("id", "")).casefold(),
            str(match.get("label", "")).casefold(),
            *(str(name).casefold() for name in match.get("trait_synonyms") or []),
        }
    ]
    candidates = exact or matches
    if len(candidates) != 1:
        options = ", ".join(
            f"{match.get('id', 'unknown')} ({match.get('label', 'unlabelled')})"
            for match in candidates[:10]
        )
        raise AmbiguousTraitError(
            f"Trait '{term}' is ambiguous. Re-run with --trait-id using one of: {options}"
        )
    trait_id = str(candidates[0].get("id", "")).strip()
    if not trait_id:
        raise ValueError(f"Trait search for '{term}' returned a record without an ontology ID.")
    return trait_id


def inspect_vcf(path: Path) -> str | None:
    """Check that a VCF holds one person's genotypes; return its genome build if stated."""
    opener = gzip.open if path.name.lower().endswith((".gz", ".bgz")) else open
    build: str | None = None
    columns: list[str] | None = None
    has_gt = has_record = False
    try:
        with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if line.startswith("##"):
                    if line.startswith("##FORMAT=<ID=GT,"):
                        has_gt = True
                    contig = re.match(r"##contig=<.*\bID=(?:chr)?1,.*\blength=(\d+)", line)
                    if contig and contig.group(1) in _CHR1_LENGTH:
                        build = _CHR1_LENGTH[contig.group(1)]
                    elif build is None and line.lower().startswith(("##reference=", "##assembly=")):
                        if re.search(r"GRCh38|hg38", line, re.IGNORECASE):
                            build = "GRCh38"
                        elif re.search(r"GRCh37|hg19|b37|hs37", line, re.IGNORECASE):
                            build = "GRCh37"
                elif line.startswith("#CHROM"):
                    columns = line.rstrip("\r\n").split("\t")
                elif line.strip():
                    has_record = True
                    break
    except (OSError, EOFError) as exc:
        raise ValueError(f"Could not read {path.name}: {exc}") from exc
    if columns is None:
        raise ValueError(
            f"{path.name} has no #CHROM header line, so it is not a VCF. A 23andMe or "
            "AncestryDNA text file belongs to the gwas-prs skill."
        )
    samples = columns[9:]
    if not samples:
        raise ValueError(f"{path.name} lists variants but no person's genotypes, so there is nothing to score.")
    if len(samples) > 1:
        shown = ", ".join(samples[:10])
        raise ValueError(
            f"{path.name} holds {len(samples)} samples ({shown}). Extract one person first, "
            "for example: bcftools view -s NAME -Oz -o one.vcf.gz FILE"
        )
    if not has_gt:
        raise ValueError(f"{path.name} does not declare the GT FORMAT field, so its genotypes cannot be read.")
    if not has_record:
        raise ValueError(f"{path.name} contains no variant records.")
    return build


def _percentile_verdict(score: dict[str, Any], requested_panel: str | None = None) -> tuple[bool | None, str | None]:
    """Return (reliable, reason) for a percentile. Only ever stricter than the engine."""
    caveat = score.get("percentile_caveat")
    value = score.get("percentile")
    if score.get("status") != "scored":
        return score.get("percentile_reliable"), caveat
    if value is None:
        return False, caveat or "No percentile is available for this model."
    if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100:
        return False, f"The engine returned {value}, which is not a percentile."
    if score.get("percentile_reliable") is not True:
        return False, caveat or "The engine did not mark this percentile as reliable."
    method = score.get("percentile_method")
    if method == "auroc_approx":
        return False, (
            "No reference distribution exists for this model. The engine compared the raw sum of "
            "weights with a curve centred on 0, which says nothing about rank in a population."
        )
    if method != "reference_panel":
        return False, (
            f"The percentile comes from the method '{method or 'not stated'}', not from the scores "
            "of a reference population."
        )
    panel = score.get("reference_panel_ancestry")
    if requested_panel not in (None, "AUTO") and panel and panel != requested_panel:
        return False, f"The percentile was computed against {panel}, not the requested {requested_panel}."
    coverage = score.get("weight_mass_coverage")
    if coverage is None:
        return False, "The share of the model's weight that was matched is not known."
    if coverage < MIN_WEIGHT_COVERAGE:
        return False, (
            f"Only {coverage:.0%} of the model's weight was matched (floor {MIN_WEIGHT_COVERAGE:.0%}). "
            "The missing weight adds nothing to the score, so its rank is not comparable."
        )
    return True, caveat


def _ancestry_inference(report: dict[str, Any]) -> dict[str, Any] | None:
    """Read how the engine resolved AUTO; it reports this only in its summary sentence."""
    if isinstance(report.get("ancestry_inference"), dict):
        return report["ancestry_inference"]
    text = str(report.get("summary") or "")
    found = re.search(r"inferred ancestry (\w+) \((\d+)% conf\)", text)
    if found:
        return {"status": "inferred", "superpopulation": found[1], "confidence": int(found[2]) / 100}
    if "ancestry inference failed" in text:
        return {"status": "failed", "superpopulation": None, "confidence": None}
    return None


def _agreement(scores: list[dict[str, Any]]) -> dict[str, Any]:
    reliable = [
        float(score["percentile"])
        for score in scores
        if score.get("status") == "scored"
        and score.get("percentile_reliable") is True
        and score.get("percentile") is not None
    ]
    if len(reliable) < 2:
        return {
            "reliable_models": len(reliable),
            "verdict": "insufficient_reliable_models",
            "percentile_min": reliable[0] if reliable else None,
            "percentile_max": reliable[0] if reliable else None,
            # One model cannot agree or disagree with anything.
            "percentile_spread": None,
            "percentile_mean": reliable[0] if reliable else None,
        }
    return {
        "reliable_models": len(reliable),
        "verdict": "descriptive_spread_only",
        "percentile_min": min(reliable),
        "percentile_max": max(reliable),
        "percentile_spread": max(reliable) - min(reliable),
        "percentile_mean": mean(reliable),
    }


def _performance_evidence(performance: Any) -> tuple[str | None, float | None]:
    """Extract display-ready effect-size and AUROC evidence from PRSResult.performance."""
    if not isinstance(performance, dict):
        return None, None

    effect_size: str | None = None
    for metric in performance.get("effect_sizes", []):
        if not isinstance(metric, dict) or metric.get("estimate") is None:
            continue
        name = str(metric.get("name_short") or "effect")
        effect_size = f"{name}={float(metric['estimate']):.2f}"
        if metric.get("ci_lower") is not None and metric.get("ci_upper") is not None:
            effect_size += (
                f" [{float(metric['ci_lower']):.2f}-{float(metric['ci_upper']):.2f}]"
            )
        break

    auroc: float | None = None
    for metric in performance.get("class_acc", []):
        if not isinstance(metric, dict) or metric.get("estimate") is None:
            continue
        if str(metric.get("name_short", "")).casefold() in {"auc", "auroc"}:
            auroc = float(metric["estimate"])
            break
    return effect_size, auroc


def map_trait_report(
    report: dict[str, Any],
    *,
    superpopulation: str,
    absolute_risks: dict[str, dict[str, Any]],
    superpopulation_defaulted: bool = False,
) -> dict[str, Any]:
    """Map the upstream trait report without flattening away uncertainty."""
    # A coordinate-build mismatch means the sample was matched against scoring
    # positions from another assembly. The raw score, its percentile and any
    # absolute risk derived from it are then uninterpretable, so absolute risk
    # is withheld rather than printed beside a mismatch flag the reader has to
    # notice for themselves.
    build_mismatch = bool(report.get("build_mismatch", False))
    inference = _ancestry_inference(report) if superpopulation == "AUTO" else None
    inference_failed = bool(inference) and inference["status"] == "failed"
    scores: list[dict[str, Any]] = []
    for row in report.get("rows", []):
        pgs_id = str(row.get("pgs_id", ""))
        score = {
            "pgs_id": pgs_id,
            "pgs_catalog_url": (
                f"https://www.pgscatalog.org/score/{pgs_id}/" if pgs_id else None
            ),
            "status": row.get("status"),
            "raw_score": row.get("score"),
            "genome_build": row.get("genome_build"),
            "variants_number": row.get("variants_number"),
            "weight_type": row.get("weight_type"),
            "variants_matched": row.get("variants_matched"),
            "variants_total": row.get("variants_total"),
            "match_rate": row.get("match_rate"),
            "weight_mass_coverage": row.get("weight_mass_coverage"),
            "percentile": row.get("percentile"),
            "percentile_method": row.get("percentile_method"),
            "percentile_reliable": row.get("percentile_reliable"),
            "percentile_caveat": row.get("percentile_caveat"),
            "requested_superpopulation": superpopulation,
            "superpopulation_applied": row.get("superpopulation_applied")
            or (None if superpopulation == "AUTO" else superpopulation),
            "superpopulation_auto_defaulted": bool(
                row.get("superpopulation_auto_defaulted", False)
                or (inference_failed and row.get("status") == "scored")
            ),
            "variants_observed": row.get("variants_observed"),
            "variants_assumed_hom_ref": row.get("variants_assumed_hom_ref"),
            "variants_unscorable_absent": row.get("variants_unscorable_absent"),
            "variants_no_call": row.get("variants_no_call"),
            "reference_panel_ancestry": row.get("reference_panel_ancestry"),
            "quality_label": row.get("quality_label"),
            "quality_summary": row.get("quality_summary"),
            "effect_size": row.get("effect_size"),
            "auroc_estimate": row.get("auroc_estimate"),
            "absolute_risk": absolute_risks.get(
                pgs_id,
                {
                    "status": "not_attempted" if row.get("status") != "scored" else "unavailable",
                    "reason": (
                        "Score failed, so absolute risk was not attempted."
                        if row.get("status") != "scored"
                        else "No absolute-risk result was returned."
                    ),
                },
            ),
            "error": row.get("error"),
        }
        reliable, caveat = _percentile_verdict(score, superpopulation)
        score["percentile_reliable"], score["percentile_caveat"] = reliable, caveat
        if reliable is False and score["absolute_risk"].get("status") == "available":
            score["absolute_risk"] = {"status": "withheld", "reason": caveat}
        if build_mismatch and score["status"] == "scored":
            score["percentile"] = None
            score["percentile_reliable"] = False
            score["percentile_caveat"] = (
                "Withheld: the input and the scoring positions use different genome builds."
            )
        if build_mismatch and score["absolute_risk"].get("status") != "not_attempted":
            score["absolute_risk"] = {
                "status": "withheld",
                "reason": (
                    "Genome build mismatch between the input and the scoring "
                    "file, so the score this risk derives from is not "
                    "interpretable. Re-run with matching coordinate builds."
                ),
            }
        scores.append(score)

    panel_ancestries = sorted(
        {
            str(score["reference_panel_ancestry"])
            for score in scores
            if score.get("reference_panel_ancestry")
        }
    )
    return {
        "trait_id": report.get("trait_id"),
        "trait": report.get("label"),
        "trait_query": report.get("trait_query"),
        "genome_build": report.get("genome_build"),
        "detected_genome_build": report.get("detected_genome_build"),
        "build_mismatch": bool(report.get("build_mismatch", False)),
        "build_note": report.get("build_note"),
        "ancestry_inference": inference,
        "profile": report.get("profile"),
        "requested_superpopulation": superpopulation,
        # An AUTO request that fell back to EUR for want of upstream evidence is
        # a silent EUR default in every sense that matters to the reader, so it
        # raises the same disclosure flag as an omitted --superpopulation.
        "superpopulation_defaulted": bool(superpopulation_defaulted)
        or any(score.get("superpopulation_auto_defaulted") for score in scores),
        "superpopulation_auto_defaulted_models": [
            score["pgs_id"]
            for score in scores
            if score.get("superpopulation_auto_defaulted")
        ],
        "reference_panel_ancestry": (
            panel_ancestries[0]
            if len(panel_ancestries) == 1
            else (", ".join(panel_ancestries) if panel_ancestries else None)
        ),
        "n_requested": report.get("n_requested", 0),
        "n_scored": report.get("n_scored", 0),
        "n_failed": report.get("n_failed", 0),
        "n_skipped": report.get("n_skipped", 0),
        "n_filtered": report.get("n_filtered", 0),
        "n_omitted": report.get("n_omitted", 0),
        "filter_summary": report.get("filter_summary"),
        "upstream_summary": report.get("summary"),
        "model_agreement": _agreement(scores),
        "scores": scores,
    }


async def _absolute_risks_for_rows(
    client: ToolClient,
    rows: list[dict[str, Any]],
    *,
    superpopulation: str,
    sex: str | None = None,
    build_mismatch: bool = False,
) -> dict[str, dict[str, Any]]:
    risks: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row.get("status") != "scored" or row.get("score") is None:
            continue
        pgs_id = str(row["pgs_id"])
        panel = superpopulation
        auto_defaulted = False
        if panel == "AUTO":
            # just-prs-mcp 0.3.1 estimates the sample's ancestry group under AUTO
            # and reports the panel it then used on each row. When it gives no
            # estimate, EUR is applied, and that must be disclosed:
            # an undisclosed EUR reference silently mis-scores everyone else.
            reported = row.get("reference_panel_ancestry")
            if reported:
                panel = str(reported)
            else:
                panel = _DEFAULT_SUPERPOPULATION
                auto_defaulted = True
        row["superpopulation_applied"] = panel
        row["superpopulation_auto_defaulted"] = auto_defaulted
        try:
            percentile = await client.call_tool(
                "percentile",
                {
                    "prs_score": row["score"],
                    "pgs_id": pgs_id,
                    "superpopulation": panel,
                    "weight_mass_coverage": row.get("weight_mass_coverage"),
                },
            )
            row.update(
                {
                    "percentile": percentile.get("percentile"),
                    "percentile_method": percentile.get("method"),
                    "percentile_reliable": percentile.get("reliable"),
                    "percentile_caveat": percentile.get("caveat"),
                    "reference_panel_ancestry": percentile.get(
                        "reference_panel_ancestry"
                    ),
                }
            )
            if not row.get("quality_label"):
                quality = await client.call_tool(
                    "assess_quality",
                    {
                        "match_rate": row.get("match_rate") or 0.0,
                        "auroc": row.get("auroc_estimate"),
                        "percentile": percentile.get("percentile"),
                        "percentile_method": percentile.get("method"),
                        "reliable": percentile.get("reliable") is True,
                        "caveat": percentile.get("caveat") or "",
                    },
                )
                row["quality_label"] = quality.get("quality_label")
                row["quality_summary"] = quality.get("summary")
            if build_mismatch:
                continue
            reliable, reason = _percentile_verdict(row, panel)
            if reliable is not True:
                risks[pgs_id] = {"status": "unavailable", "reason": reason}
                continue
            z_score = percentile.get("z_score")
            if z_score is None:
                raise McpCallError("Percentile result did not include a z-score.")
            risk = await client.call_tool(
                "absolute_risk",
                {"pgs_id": pgs_id, "z_score": z_score, **({"sex": sex} if sex else {})},
            )
            value = risk.get("absolute_risk")
            if not isinstance(value, (int, float)) or not 0 < value < 1:
                raise McpCallError(f"The engine returned {value} as an absolute risk, which is not a probability.")
            risks[pgs_id] = {"status": "available", **risk}
        except McpCallError as exc:
            risks[pgs_id] = {"status": "unavailable", "reason": str(exc)}
    return risks


async def analyze_with_client(
    *,
    client: ToolClient,
    input_path: Path,
    trait: str | None,
    trait_id: str | None,
    pgs_id: str | None,
    superpopulation: str,
    profile: str,
    top_n: int,
    limit: int | None,
    superpopulation_defaulted: bool = False,
    genome_build: str | None = None,
    build_note: str | None = None,
    sex: str | None = None,
) -> dict[str, Any]:
    """Run the live MCP workflow using only the input's resolved local path."""
    resolved_input = input_path.expanduser().resolve()
    if pgs_id:
        computed = await client.call_tool(
            "compute_prs",
            {
                "vcf_path": str(resolved_input),
                "pgs_id": pgs_id,
                "attach_performance": True,
                **({"genome_build": genome_build} if genome_build else {}),
                **({"infer_ancestry": True} if superpopulation == "AUTO" else {}),
            },
        )
        effect_size, auroc_estimate = _performance_evidence(computed.get("performance"))
        inference: dict[str, Any] | None = None
        if superpopulation == "AUTO":
            ancestry = computed.get("sample_ancestry") or {}
            group = str(ancestry.get("superpopulation") or "").upper()
            known = group in _SUPERPOPULATIONS - {"AUTO"}
            inference = {
                "status": "inferred" if known else "failed",
                "superpopulation": group if known else None,
                "confidence": ancestry.get("confidence") if known else None,
            }
        row = {
            "pgs_id": pgs_id,
            "reference_panel_ancestry": inference["superpopulation"] if inference else None,
            "variants_observed": computed.get("variants_observed"),
            "variants_assumed_hom_ref": computed.get("variants_assumed_hom_ref"),
            "variants_unscorable_absent": computed.get("variants_unscorable_absent"),
            "variants_no_call": computed.get("variants_no_call"),
            "status": "scored",
            "score": computed.get("score"),
            "genome_build": computed.get("genome_build"),
            "variants_number": computed.get("variants_total"),
            "variants_matched": computed.get("variants_matched"),
            "variants_total": computed.get("variants_total"),
            "match_rate": computed.get("match_rate"),
            "weight_mass_coverage": computed.get("weight_mass_coverage"),
            "percentile": computed.get("percentile"),
            "percentile_method": computed.get("percentile_method"),
            "percentile_reliable": None,
            "quality_label": None,
            "quality_summary": None,
            "effect_size": effect_size,
            "auroc_estimate": auroc_estimate,
            "error": None,
        }
        risks = await _absolute_risks_for_rows(
            client,
            [row],
            superpopulation=superpopulation,
            sex=sex,
            build_mismatch=bool(computed.get("build_mismatch")),
        )
        pseudo_report = {
            "trait_id": None,
            "label": computed.get("trait_reported") or pgs_id,
            "genome_build": computed.get("genome_build"),
            "detected_genome_build": computed.get("detected_genome_build"),
            "build_mismatch": computed.get("build_mismatch", False),
            "build_note": build_note,
            "ancestry_inference": inference,
            "profile": "single-score",
            "n_requested": 1,
            "n_scored": 1,
            "n_failed": 0,
            "n_skipped": 0,
            "n_filtered": 0,
            "n_omitted": 0,
            "filter_summary": None,
            "summary": f"Computed {pgs_id}.",
            "rows": [row],
        }
        return map_trait_report(
            pseudo_report,
            superpopulation=superpopulation,
            absolute_risks=risks,
            superpopulation_defaulted=superpopulation_defaulted,
        )

    resolved_trait_id = trait_id
    if resolved_trait_id is None:
        matches = await client.call_tool(
            "search_traits",
            {"term": trait, "limit": 10, "include_pgs_ids": False},
        )
        if not isinstance(matches, list):
            raise McpCallError("search_traits returned an unexpected payload.")
        resolved_trait_id = resolve_trait(str(trait), matches)

    by_trait_arguments: dict[str, Any] = {
        "trait_id": resolved_trait_id,
        "vcf_path": str(resolved_input),
        "interpret": True,
        "superpopulation": superpopulation,
        "profile": profile,
        "top_n": top_n,
    }
    if genome_build is not None:
        by_trait_arguments["genome_build"] = genome_build
    if limit is not None:
        by_trait_arguments["limit"] = limit
    report = await client.call_tool(
        "compute_prs_by_trait",
        by_trait_arguments,
    )
    if not isinstance(report, dict):
        raise McpCallError("compute_prs_by_trait returned an unexpected payload.")
    inference = _ancestry_inference(report) if superpopulation == "AUTO" else None
    if inference and inference["superpopulation"]:
        for row in report.get("rows", []):
            if row.get("status") == "scored" and not row.get("reference_panel_ancestry"):
                row["reference_panel_ancestry"] = inference["superpopulation"]
    risks = await _absolute_risks_for_rows(
        client,
        list(report.get("rows", [])),
        superpopulation=superpopulation,
        sex=sex,
        build_mismatch=bool(report.get("build_mismatch")),
    )
    report["trait_query"] = trait
    report["build_note"] = build_note
    return map_trait_report(
        report,
        superpopulation=superpopulation,
        absolute_risks=risks,
        superpopulation_defaulted=superpopulation_defaulted,
    )


def _warn_before_overwrite(output_dir: Path) -> None:
    if output_dir.exists() and any(output_dir.iterdir()):
        typer.echo(
            f"WARNING: output directory contains files that may be overwritten: {output_dir}",
            err=True,
        )


def _format_fraction(value: Any) -> str:
    return "n/a" if value is None else f"{float(value):.1%}"


def _format_number(value: Any, digits: int = 2) -> str:
    return "n/a" if value is None else f"{float(value):.{digits}f}"


def _risk_text(risk: dict[str, Any]) -> str:
    """An absolute risk means nothing without its baseline and what the baseline counts."""
    if risk.get("status") != "available":
        return str(risk.get("status", "unavailable"))
    text = _format_fraction(risk.get("absolute_risk"))
    details = []
    if risk.get("prevalence_type"):
        details.append(f"{risk['prevalence_type']} risk")
    if risk.get("population_prevalence") is not None:
        details.append(f"baseline {_format_fraction(risk['population_prevalence'])}")
    return f"{text} ({'; '.join(details)})" if details else text


def _report_notes(data: dict[str, Any]) -> list[str]:
    """Facts a reader needs next to the table, one line each."""
    notes: list[str] = []
    query, trait = data.get("trait_query"), str(data.get("trait") or "")
    if query and query.strip().casefold() != trait.casefold():
        notes.append(f'You searched for "{query}"; the scores are for "{trait}".')
    if data.get("build_note"):
        notes.append(data["build_note"])
    inference = data.get("ancestry_inference") or {}
    if inference.get("status") == "inferred":
        confidence = inference.get("confidence")
        notes.append(
            f"Ancestry group estimated from the genotypes: {inference['superpopulation']}"
            + (f" (confidence {confidence:.0%})." if confidence is not None else ".")
        )
    for score in data["scores"]:
        pgs = score["pgs_id"]
        if score.get("status") == "failed":
            notes.append(f"{pgs} failed: {score.get('error') or 'no reason given'}")
            continue
        if score.get("percentile_reliable") is not True and score.get("percentile_caveat"):
            notes.append(f"{pgs}, percentile not usable: {score['percentile_caveat']}")
        assumed = score.get("variants_assumed_hom_ref")
        if assumed:
            notes.append(
                f"{pgs}: {assumed} of {score.get('variants_matched')} matched variants are not in the "
                "file and were assumed to match the reference genome."
            )
        risk = score["absolute_risk"]
        for caveat in risk.get("caveats") or []:
            notes.append(f"{pgs}, absolute risk: {caveat}")
    return notes


def _report_markdown(
    data: dict[str, Any],
    *,
    input_path: Path,
    demo: bool,
    saved: bool = False,
) -> str:
    agreement = data["model_agreement"]
    requested = str(data.get("requested_superpopulation") or _DEFAULT_SUPERPOPULATION)
    auto_defaulted_models = data.get("superpopulation_auto_defaulted_models") or []
    if auto_defaulted_models:
        requested_label = (
            f"{requested} (resolved to {_DEFAULT_SUPERPOPULATION} — the "
            "sample's ancestry could not be estimated)"
        )
    elif data.get("superpopulation_defaulted"):
        requested_label = f"{requested} (default — not explicitly chosen)"
    else:
        requested_label = requested
    panel_ancestry = data.get("reference_panel_ancestry") or "unknown"
    header = generate_report_header(
        title="just-prs Polygenic Risk Report",
        skill_name=SKILL_NAME,
        skill_version=SKILL_VERSION,
        input_files=[input_path],
        extra_metadata={
            "Mode": (
                "Synthetic offline demo" if demo else "Saved just-prs-mcp report" if saved else "Live local MCP"
            ),
            "Trait": str(data.get("trait") or "unknown"),
            "Trait ontology ID": str(data.get("trait_id") or "single score"),
            "Genome build": str(data.get("genome_build") or "unknown"),
            "Requested ancestry": requested_label,
            "Reference panel ancestry": str(panel_ancestry),
        },
    )
    lines = [header]
    if demo:
        lines.extend(
            [
                "> **DEMO:** every number below is a stored, invented response that shows the "
                "report format. Nothing was calculated from the VCF, and the figures are not "
                "real properties of the PGS IDs shown.",
                "",
            ]
        )
    if data.get("build_mismatch"):
        lines.extend(
            [
                "> **WARNING:** the input and the scoring files use different "
                "genome builds. Variants were matched across assemblies, so the "
                "scores below are not interpretable. Percentiles and absolute risk have been "
                "withheld. Re-run with matching coordinate builds before reading "
                "anything into these numbers.",
                "",
            ]
        )
    if auto_defaulted_models:
        lines.extend(
            [
                "> **WARNING:** `--superpopulation AUTO` could not be resolved for "
                f"{', '.join(auto_defaulted_models)}: the engine did not "
                "give an ancestry estimate for this sample. "
                f"They fell back to **{_DEFAULT_SUPERPOPULATION}**, so those "
                "percentiles and absolute-risk figures are EUR-referenced. Pass "
                "`--superpopulation` explicitly (AFR/AMR/EAS/EUR/SAS) if that "
                "assumption is wrong.",
                "",
            ]
        )
    elif data.get("superpopulation_defaulted"):
        lines.extend(
            [
                "> **WARNING:** `--superpopulation` was omitted, so percentiles and "
                f"absolute-risk figures are **EUR-referenced** by default. Pass "
                "`--superpopulation` explicitly (AFR/AMR/EAS/EUR/SAS) or `AUTO` if "
                "this ancestry assumption is wrong.",
                "",
            ]
        )
    build_check = (
        str(bool(data.get("build_mismatch")))
        if data.get("build_mismatch") or data.get("detected_genome_build")
        else "not checked (the file does not state its genome build)"
    )
    notes = _report_notes(data)
    lines.extend(
        [
            "## Summary",
            "",
            str(data.get("upstream_summary") or "PRS computation complete."),
            "",
            f"- Scored models: **{data.get('n_scored', 0)}**",
            f"- Failed models: **{data.get('n_failed', 0)}**",
            f"- Curated out: **{data.get('n_filtered', 0)}**",
            f"- Not computed (`--limit`): **{data.get('n_skipped', 0)}**",
            f"- Computed but not shown (`--top-n`): **{data.get('n_omitted', 0)}**",
            f"- Build mismatch: **{build_check}**",
            f"- Requested ancestry: **{requested_label}**",
            f"- Reference panel ancestry: **{panel_ancestry}**",
            "",
            "## Model agreement",
            "",
            f"- Reliable models: **{agreement['reliable_models']}**",
            f"- Verdict: **{agreement['verdict']}**",
            f"- Reliable percentile range: **{_format_number(agreement['percentile_min'])}–"
            f"{_format_number(agreement['percentile_max'])}**",
            f"- Descriptive percentile spread: **{_format_number(agreement['percentile_spread'])}**",
            "",
            "This is a descriptive comparison of reliable models, not a clinical "
            "confidence threshold.",
            "",
            "## Score details",
            "",
            "| PGS ID | Status | Percentile | Reference ancestry | Reliable | C_wt | "
            "Match rate | Quality | Absolute risk |",
            "|---|---|---:|---|---|---:|---:|---|---|",
        ]
    )
    for score in data["scores"]:
        risk = score["absolute_risk"]
        risk_text = _risk_text(risk)
        lines.append(
            "| [{pgs}]({url}) | {status} | {pct} | {ancestry} | {reliable} | {coverage} | "
            "{match_rate} | {quality} | {risk} |".format(
                pgs=score["pgs_id"],
                url=score["pgs_catalog_url"],
                status=score.get("status") or "unknown",
                pct=_format_number(score.get("percentile")),
                ancestry=score.get("reference_panel_ancestry") or "n/a",
                reliable=score.get("percentile_reliable"),
                coverage=_format_fraction(score.get("weight_mass_coverage")),
                match_rate=_format_fraction(score.get("match_rate")),
                quality=score.get("quality_label") or "n/a",
                risk=risk_text,
            )
        )
    if not data["scores"]:
        lines.extend(["", "No model is shown: every computed model was removed by the filters below."])
    if notes:
        lines.extend(["", "## Notes on these results", "", *[f"- {note}" for note in notes]])
    lines.extend(
        [
            "",
            "## Interpretation boundaries",
            "",
            "- A PRS measures genetic predisposition, not the trait itself and not a diagnosis.",
            "- Percentiles are meaningful only when the reference-panel ancestry is appropriate.",
            "- Absolute-risk percentages may use a single-population prevalence baseline "
            "upstream, so they can be ancestry-inconsistent with an ancestry-stratified "
            "percentile even when both numbers are shown.",
            "- Low C_wt, unreliable percentiles, model disagreement, and build mismatches must not be hidden.",
            "- Lifestyle, environment, age, family history, and genetic factors outside the model also matter.",
            "",
            "## Curation provenance",
            "",
            str(data.get("filter_summary") or "No model-filter summary was returned."),
            "",
            f"Upstream engine: `just-prs-mcp=={JUST_PRS_MCP_VERSION}` via local stdio.",
            "",
            generate_report_footer().strip(),
            "",
        ]
    )
    return "\n".join(lines)


def _write_scores_csv(output_dir: Path, scores: list[dict[str, Any]]) -> Path:
    table_dir = output_dir / "tables"
    table_dir.mkdir(parents=True, exist_ok=True)
    path = table_dir / "scores.csv"
    fieldnames = [
        "pgs_id",
        "status",
        "raw_score",
        "variants_matched",
        "variants_total",
        "match_rate",
        "weight_mass_coverage",
        "percentile",
        "percentile_method",
        "percentile_reliable",
        "reference_panel_ancestry",
        "quality_label",
        "auroc_estimate",
        "absolute_risk_status",
        "absolute_risk",
        "risk_ratio",
        "population_prevalence",
        "prevalence_type",
        "percentile_caveat",
        "error",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for score in scores:
            risk = score["absolute_risk"]
            writer.writerow(
                {
                    **{key: score.get(key) for key in fieldnames if not key.startswith("absolute_")},
                    "absolute_risk_status": risk.get("status"),
                    "absolute_risk": risk.get("absolute_risk"),
                    "risk_ratio": risk.get("risk_ratio"),
                    "population_prevalence": risk.get("population_prevalence"),
                    "prevalence_type": risk.get("prevalence_type"),
                }
            )
    return path


def _write_reproducibility(
    output_dir: Path,
    *,
    input_path: Path,
    demo: bool,
    trait: str | None = None,
    trait_id: str | None = None,
    pgs_id: str | None = None,
    superpopulation: str = "EUR",
    profile: str = "curated",
    top_n: int = 5,
    limit: int | None = None,
    genome_build: str | None = None,
    sex: str | None = None,
    saved: bool = False,
) -> Path:
    args: list[str] = ["--demo"] if demo else ["--saved-report" if saved else "--input", shlex.quote(str(input_path))]
    if saved and superpopulation != "AUTO":
        args.extend(["--superpopulation", superpopulation])
    if not demo and not saved:
        if trait:
            args.extend(["--trait", shlex.quote(trait)])
        if trait_id:
            args.extend(["--trait-id", trait_id])
        if pgs_id:
            args.extend(["--pgs-id", pgs_id])
        args.extend(
            [
                "--superpopulation",
                superpopulation,
                "--profile",
                profile,
                "--top-n",
                str(top_n),
            ]
        )
        if limit is not None:
            args.extend(["--limit", str(limit)])
        if genome_build is not None:
            args.extend(["--genome-build", genome_build])
        if sex is not None:
            args.extend(["--sex", sex])
    args.extend(["--output", ReproShell('"$OUTPUT_DIR"')])
    command = " \\\n  ".join(['"${RUNNER[@]}"', *args])
    # write_commands_sh adds the shebang, the trailing newline and the execute bit.
    body = "\n".join(
        [
            "set -euo pipefail",
            'SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"',
            'OUTPUT_DIR="$(dirname "$SCRIPT_DIR")"',
            *CLAWBIO_ROOT_SEARCH,
            f': "${{CLAWBIO_PACKAGE_SPEC:=clawbio[just-prs]=={distribution_version("clawbio")}}}"',
            'CLAWBIO_SCRIPT="$CLAWBIO_ROOT/skills/just-prs-mcp/just_prs_mcp_bridge.py"',
            'if [[ -f "$CLAWBIO_ROOT/pyproject.toml" ]]; then',
            '  RUNNER=(uv run --project "$CLAWBIO_ROOT" --extra just-prs python "$CLAWBIO_SCRIPT")',
            "else",
            '  RUNNER=(uv run --no-project --with "$CLAWBIO_PACKAGE_SPEC" clawbio run just-prs)',
            "fi",
            command,
        ]
    )
    return write_commands_sh(output_dir, body)


def write_bundle(
    output_dir: Path,
    data: dict[str, Any],
    *,
    input_path: Path,
    demo: bool,
    trait: str | None = None,
    trait_id: str | None = None,
    pgs_id: str | None = None,
    superpopulation: str = "EUR",
    superpopulation_defaulted: bool = False,
    profile: str = "curated",
    top_n: int = 5,
    limit: int | None = None,
    warn_before_overwrite: bool = True,
    genome_build: str | None = None,
    sex: str | None = None,
    saved: bool = False,
) -> dict[str, Any]:
    """Write the stable ClawBio report/result/table/reproducibility contract."""
    if warn_before_overwrite:
        _warn_before_overwrite(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = dict(data)
    payload["requested_superpopulation"] = superpopulation
    # AUTO that fell back to EUR is recorded by map_trait_report; keep it.
    superpopulation_defaulted = bool(superpopulation_defaulted or payload.get("superpopulation_defaulted"))
    payload["superpopulation_defaulted"] = superpopulation_defaulted
    if "reference_panel_ancestry" not in payload:
        panel_ancestries = sorted(
            {
                str(score["reference_panel_ancestry"])
                for score in payload.get("scores", [])
                if score.get("reference_panel_ancestry")
            }
        )
        payload["reference_panel_ancestry"] = (
            panel_ancestries[0]
            if len(panel_ancestries) == 1
            else (", ".join(panel_ancestries) if panel_ancestries else None)
        )
    report_path = output_dir / "report.md"
    write_text_lf(
        report_path,
        _report_markdown(payload, input_path=input_path, demo=demo, saved=saved),
    )
    scores_path = _write_scores_csv(output_dir, payload["scores"])
    input_checksum = sha256_file(input_path)
    ok = int(payload.get("n_scored", 0)) > 0
    result_path = write_result_json(
        output_dir=output_dir,
        skill=SKILL_NAME,
        version=SKILL_VERSION,
        summary={
            "trait": payload.get("trait"),
            "trait_id": payload.get("trait_id"),
            "models_scored": payload.get("n_scored", 0),
            "models_failed": payload.get("n_failed", 0),
            "reliable_models": payload["model_agreement"]["reliable_models"],
            "requested_superpopulation": superpopulation,
            "superpopulation_defaulted": superpopulation_defaulted,
            "reference_panel_ancestry": payload.get("reference_panel_ancestry"),
            "demo": demo,
            "just_prs_mcp_version": JUST_PRS_MCP_VERSION,
        },
        data=payload,
        input_checksum=input_checksum,
        # The demo and a saved report do not query PGS Catalog, so they record no dataset.
        datasets=[] if demo or saved else [Dataset("https://www.pgscatalog.org", "PGS Catalog", date.today().isoformat())],
        status="ok" if ok else "failed",
        ok=ok,
    )
    commands_path = _write_reproducibility(
        output_dir,
        input_path=input_path,
        demo=demo,
        trait=trait,
        trait_id=trait_id,
        pgs_id=pgs_id,
        superpopulation=superpopulation,
        profile=profile,
        top_n=top_n,
        limit=limit,
        genome_build=genome_build,
        sex=sex,
        saved=saved,
    )
    # Bounds mirror the just-prs extra in pyproject.toml; uv supplies uvx for the pinned server.
    environment_path = write_environment_yml(
        output_dir,
        env_name="clawbio-just-prs-mcp",
        pip_deps=["fastmcp>=4.1.5,<5", "typer>=0.27.3,<1"],
        conda_deps=["uv"],
    )
    write_checksums(
        [report_path, result_path, scores_path, commands_path, environment_path],
        output_dir,
        anchor=output_dir,
    )
    return json.loads(result_path.read_text(encoding="utf-8"))


def run_demo(output_dir: Path) -> dict[str, Any]:
    """Run a deterministic offline demo using an upstream-shaped cached response."""
    report = json.loads(_DEMO_REPORT.read_text(encoding="utf-8"))
    risks = {
        str(row["pgs_id"]): {
            "status": "unavailable",
            "reason": "Offline demo does not call prevalence services.",
        }
        for row in report["rows"]
        if row.get("status") == "scored"
    }
    data = map_trait_report(
        report,
        superpopulation="EUR",
        absolute_risks=risks,
        superpopulation_defaulted=False,
    )
    return write_bundle(
        output_dir,
        data,
        input_path=_DEMO_VCF,
        demo=True,
        superpopulation="EUR",
        superpopulation_defaulted=False,
    )


def load_saved_report(path: Path) -> dict[str, Any]:
    """Read a report that just-prs-mcp's compute_prs_by_trait saved or returned."""
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read {path.name} as JSON: {exc}") from exc
    if isinstance(report, dict) and isinstance(report.get("result"), dict):
        report = report["result"]
    rows = report.get("rows") if isinstance(report, dict) else None
    if not isinstance(rows, list) or not all(isinstance(row, dict) and row.get("pgs_id") for row in rows):
        raise ValueError(
            f"{path.name} is not a just-prs-mcp trait report: it needs a 'rows' list with one "
            "'pgs_id' per row."
        )
    scored = sum(row.get("status") == "scored" for row in rows)
    report.setdefault("n_scored", scored)
    report.setdefault("n_failed", len(rows) - scored)
    return report


def run_saved_report(
    path: Path, output_dir: Path, *, superpopulation: str | None = None
) -> dict[str, Any]:
    """Check and report a saved engine response, without network or VCF."""
    report = load_saved_report(path)
    # With no panel named, each row keeps the panel that it was computed with.
    panel = superpopulation or "AUTO"
    risks = {
        str(row["pgs_id"]): {
            "status": "unavailable",
            "reason": "A saved trait report does not contain absolute risks.",
        }
        for row in report["rows"]
        if row.get("status") == "scored"
    }
    data = map_trait_report(report, superpopulation=panel, absolute_risks=risks)
    return write_bundle(
        output_dir, data, input_path=path, demo=False, superpopulation=panel, saved=True
    )


async def _run_live(
    *,
    input_path: Path,
    output_dir: Path,
    trait: str | None,
    trait_id: str | None,
    pgs_id: str | None,
    superpopulation: str,
    profile: str,
    top_n: int,
    limit: int | None,
    timeout_seconds: int,
    superpopulation_defaulted: bool = False,
    genome_build: str | None = None,
    build_note: str | None = None,
    sex: str | None = None,
) -> dict[str, Any]:
    _warn_before_overwrite(output_dir)
    log_path = output_dir / "reproducibility" / "mcp.stderr.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    async with JustPrsMcpClient(
        server_command(),
        server_environment(),
        timeout_seconds=timeout_seconds,
        log_file=log_path,
    ) as client:
        data = await analyze_with_client(
            client=client,
            input_path=input_path,
            trait=trait,
            trait_id=trait_id,
            pgs_id=pgs_id,
            superpopulation=superpopulation,
            profile=profile,
            top_n=top_n,
            limit=limit,
            superpopulation_defaulted=superpopulation_defaulted,
            genome_build=genome_build,
            build_note=build_note,
            sex=sex,
        )
    return write_bundle(
        output_dir,
        data,
        input_path=input_path,
        demo=False,
        trait=trait,
        trait_id=trait_id,
        pgs_id=pgs_id,
        superpopulation=superpopulation,
        superpopulation_defaulted=superpopulation_defaulted,
        profile=profile,
        top_n=top_n,
        limit=limit,
        warn_before_overwrite=False,
        genome_build=genome_build,
        sex=sex,
    )


def main(
    input_path: Path | None = typer.Option(None, "--input", help="Local VCF/VCF.GZ path."),
    output: Path = typer.Option(Path("output/just-prs"), "--output", help="Report directory."),
    demo: bool = typer.Option(False, "--demo", help="Run the deterministic offline demo."),
    trait: str | None = typer.Option(None, "--trait", help="Trait search term."),
    trait_id: str | None = typer.Option(None, "--trait-id", help="Exact EFO or MONDO ID."),
    pgs_id: str | None = typer.Option(None, "--pgs-id", help="Exact PGS Catalog score ID."),
    superpopulation: str | None = typer.Option(
        None,
        "--superpopulation",
        help=SUPERPOPULATION_HELP,
    ),
    profile: str = typer.Option("curated", "--profile", help="curated or all."),
    top_n: int = typer.Option(5, "--top-n", min=1, help="Maximum returned trait models."),
    limit: int | None = typer.Option(
        None, "--limit", min=1, help="Maximum PGS models computed before curation."
    ),
    timeout_seconds: int = typer.Option(
        3600, "--timeout-seconds", min=30, help="Local MCP call timeout."
    ),
    genome_build: str | None = typer.Option(
        None, "--genome-build", help="GRCh37 or GRCh38. Default: read from the VCF header."
    ),
    sex: str | None = typer.Option(
        None, "--sex", help="male or female; selects the prevalence used for absolute risk."
    ),
    saved_report: Path | None = typer.Option(
        None,
        "--saved-report",
        help="Report from a trait report that just-prs-mcp saved earlier (JSON). Offline; no VCF needed.",
    ),
) -> None:
    """Compute evidence-aware PRS reports through a pinned local MCP server."""
    output = output.expanduser().resolve()
    if sum([demo, input_path is not None, saved_report is not None]) > 1:
        raise typer.BadParameter(
            "Use only one of --demo, --input and --saved-report. The demo ignores your file "
            "and shows invented numbers."
        )
    if saved_report is not None:
        saved_report = saved_report.expanduser().resolve()
        try:
            panel = normalize_superpopulation(superpopulation)[0] if superpopulation else None
            result = run_saved_report(saved_report, output, superpopulation=panel)
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
        typer.echo(json.dumps(result["summary"], indent=2))
        if not result.get("ok", False):
            raise typer.Exit(code=1)
        return
    if demo:
        result = run_demo(output)
        typer.echo(json.dumps(result["summary"], indent=2))
        return

    if input_path is None:
        raise typer.BadParameter("--input is required unless --demo is used.")
    input_path = input_path.expanduser().resolve()
    if not input_path.is_file():
        raise typer.BadParameter(f"Input VCF does not exist: {input_path}")
    if not input_path.name.lower().endswith((".vcf", ".vcf.gz", ".vcf.bgz")):
        raise typer.BadParameter("--input must be a VCF, VCF.GZ, or VCF.BGZ file.")
    selectors = [bool(trait), bool(trait_id), bool(pgs_id)]
    if sum(selectors) != 1:
        raise typer.BadParameter("Provide exactly one of --trait, --trait-id, or --pgs-id.")
    if pgs_id:
        pgs_id = pgs_id.strip().upper()
        if not _PGS_ID.fullmatch(pgs_id):
            raise typer.BadParameter("--pgs-id must be PGS followed by six digits, for example PGS000014.")
    if sex is not None and sex.lower() not in {"male", "female"}:
        raise typer.BadParameter("--sex must be male or female.")
    if genome_build is not None and genome_build not in {"GRCh37", "GRCh38"}:
        raise typer.BadParameter("--genome-build must be GRCh37 or GRCh38.")
    try:
        resolved_superpopulation, superpopulation_defaulted = normalize_superpopulation(
            superpopulation
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    if superpopulation_defaulted:
        emit_superpopulation_default_warning(resolved_superpopulation)
    if profile not in {"curated", "all"}:
        raise typer.BadParameter("--profile must be curated or all.")
    try:
        header_build = inspect_vcf(input_path)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    build_note = None
    if genome_build is None:
        genome_build = header_build
        if genome_build is None:
            build_note = (
                "The VCF header does not state its genome build, so GRCh38 was assumed. If the file is "
                "GRCh37, the scores are wrong: run again with `--genome-build GRCh37`."
            )
            typer.echo(f"WARNING: {build_note}", err=True)
    if shutil.which("uvx") is None:
        typer.echo("ERROR: uvx was not found, so the scoring engine cannot start. No score was computed.", err=True)
        raise typer.Exit(code=1)

    try:
        result = asyncio.run(
            _run_live(
                input_path=input_path,
                output_dir=output,
                trait=trait,
                trait_id=trait_id,
                pgs_id=pgs_id,
                superpopulation=resolved_superpopulation,
                profile=profile,
                top_n=top_n,
                limit=limit,
                timeout_seconds=timeout_seconds,
                superpopulation_defaulted=superpopulation_defaulted,
                genome_build=genome_build,
                build_note=build_note,
                sex=sex.lower() if sex else None,
            )
        )
    except (AmbiguousTraitError, McpCallError, ValueError) as exc:
        typer.echo(
            f"ERROR: {exc}\nNo score was computed, and no report was written. A live run needs to reach "
            "pypi.org, www.pgscatalog.org, ftp.ebi.ac.uk and huggingface.co.",
            err=True,
        )
        raise typer.Exit(code=1) from exc

    typer.echo(json.dumps(result["summary"], indent=2))
    if not result.get("ok", False):
        raise typer.Exit(code=1)


if __name__ == "__main__":
    typer.run(main)
