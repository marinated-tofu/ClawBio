#!/usr/bin/env python3
"""Profile Report — unified personal genomic profile report generator.

Reads a PatientProfile JSON and synthesizes all skill results into a single
human-readable markdown document. No re-computation — presentation only.

Usage:
    python profile_report.py --profile <profile.json> --output <dir>
    python profile_report.py --demo --output <dir>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Project root setup
# ---------------------------------------------------------------------------

_SCRIPT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _SCRIPT_DIR.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.checksums import sha256_file
from clawbio.common.report import DISCLAIMER, skill_version, write_result_json
from clawbio.common.reproducibility import (
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
    ReproShell,
)
from clawbio.common.textio import write_text_lf_atomic

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

VERSION = skill_version(__file__)
ALL_SKILLS = ["pharmgx", "nutrigx", "prs", "compare"]
SKILL_TITLES = {"pharmgx": "Pharmacogenomics", "nutrigx": "Nutrition", "prs": "Disease Risk", "compare": "Ancestry"}

# Genes that both pharmgx and nutrigx genotype. PRS results name no genes, so no PRS overlap can be shown.
CROSS_DOMAIN_GENES = {
    "CYP1A2": {"pharmgx": "clozapine metabolism", "nutrigx": "caffeine metabolism"},
    "MTHFR": {"pharmgx": "methotrexate", "nutrigx": "folate metabolism"},
}

DRUG_GROUPS = [
    ("avoid", "🔴 Drugs to Avoid"),
    ("caution", "🟡 Drugs Requiring Caution"),
    ("standard", "🟢 Standard Use Drugs"),
    ("indeterminate", "⚪ No Result: Genotype Data Insufficient"),
]


# ---------------------------------------------------------------------------
# Profile loader
# ---------------------------------------------------------------------------


def load_profile(profile_path: str | Path) -> dict:
    """Load and validate a PatientProfile JSON file.

    Returns the raw profile dict with keys: metadata, genotypes, ancestry, skill_results.
    Raises ValueError if the file is missing or invalid.
    """
    path = Path(profile_path)
    if not path.is_file():
        raise ValueError(f"Profile not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(
            f"{path} is not a PatientProfile JSON file ({exc}). If it is a genotype file, run "
            "`python clawbio.py run full-profile --input <file>` first and pass the profile that makes."
        ) from exc
    if not isinstance(data, dict):
        raise ValueError("Profile must be a JSON object with 'metadata' and 'genotypes'. A genotype file is not a profile.")
    for section in ("metadata", "genotypes"):
        if section not in data:
            raise ValueError(f"Profile missing '{section}' section")
    if data.get("skill_results") is None:
        data["skill_results"] = {}
    for section in ("metadata", "genotypes", "skill_results"):
        if not isinstance(data[section], dict):
            raise ValueError(f"Profile section '{section}' must be a JSON object")
    return data


def failed_skills(profile: dict) -> list[str]:
    """Skills whose stored result says that the run did not succeed."""
    results = _dict(profile.get("skill_results"))
    failed = []
    for skill in ALL_SKILLS:
        envelope = _dict(_dict(results.get(skill)).get("data"))
        if envelope.get("ok") is False or str(envelope.get("status", "")).lower() in ("error", "failed"):
            failed.append(skill)
    return failed


def get_completed_skills(profile: dict) -> list[str]:
    """Return list of skill names that have results in the profile."""
    results = _dict(profile.get("skill_results"))
    failed = failed_skills(profile)
    return [s for s in ALL_SKILLS if results.get(s) and s not in failed]


def input_mismatches(profile: dict) -> list[str]:
    """Skills whose result was computed from another file than this profile's genotypes.

    Skills store a truncated SHA-256, so the shorter value is compared as a prefix.
    """
    own = _digest(_dict(profile.get("metadata")).get("checksum"))
    if not own:
        return []
    mismatched = []
    for skill in get_completed_skills(profile):
        theirs = _digest(_get_nested(profile, "skill_results", skill, "data", "input_checksum"))
        if theirs and not (own.startswith(theirs) or theirs.startswith(own)):
            mismatched.append(skill)
    return mismatched


def profile_warnings(profile: dict) -> list[str]:
    """Problems a reader must know before using the report."""
    warnings = [
        f"The {skill} result was computed from a different genotype file than this profile. It may belong to another "
        f"person. Do not use it until {skill} has been run again on this profile."
        for skill in input_mismatches(profile)
    ]
    warnings += [f"The {skill} run failed, so it has no result here." for skill in failed_skills(profile)]
    return warnings


def _get_prs_scores(results: dict) -> list[dict]:
    """Return PRS rows from demo profiles or current gwas-prs envelopes."""
    prs_data = _get_nested(results, "prs", "data", "data")
    if not isinstance(prs_data, dict):
        return []
    scores = prs_data.get("scores")
    if scores is None:
        scores = prs_data.get("results")
    if not isinstance(scores, list):
        return []
    normalised = []
    for score in scores:
        if not isinstance(score, dict):
            continue
        row = dict(score)
        row["raw_score"] = _number(row.get("raw_score"))
        row["percentile"] = _number(row.get("percentile"), 0, 100)
        if row["percentile"] is None:
            row["risk_category"] = None
        scope = row.get("interpretation_scope")
        assessment = row.get("evidence_assessment")
        if scope == "synthetic_demo_only" or (scope is None and assessment is None and _is_curated_panel(row)):
            row["_evidence_scope"] = "illustrative"
            row["risk_category"] = "Illustrative only"
        elif scope is not None or assessment is not None:
            # Never revive stale top-level percentiles after an evidence refusal.
            row["_evidence_scope"] = "withheld"
            row["percentile"] = None
            row["risk_category"] = "Withheld"
            if isinstance(assessment, dict) and scope == "research_percentile":
                pct = _number(assessment.get("percentile"), 0, 100)
                if assessment.get("status") == "supported" and pct is not None:
                    row["_evidence_scope"] = "research"
                    row["percentile"] = pct
                    row["risk_category"] = "Research only"
        normalised.append(row)
    return normalised


def _is_curated_panel(score: dict) -> bool:
    return bool(score.get("curated_demo_panel") or score.get("curated_panel_id")
                or str(score.get("score_id", "")).startswith("CLAWBIO-"))


def _drug_groups(pgx: dict) -> list[tuple[str, str, list[dict]]]:
    """(key, title, drugs) for every classification, including any this report does not know."""
    recs = _dict(pgx.get("drug_recommendations"))
    titles = DRUG_GROUPS + [(key, f"⚪ Other Classification: {_cell(key)}") for key in recs
                            if key not in dict(DRUG_GROUPS)]
    return [(key, title, [d for d in _list(recs.get(key)) if isinstance(d, dict)]) for key, title in titles]


# ---------------------------------------------------------------------------
# Section renderers
# ---------------------------------------------------------------------------


def render_executive_summary(profile: dict) -> str:
    """Generate bullet-point executive summary of all available results."""
    lines = ["## Executive Summary", ""]
    results = _dict(profile.get("skill_results"))
    renderers = {"pharmgx": _summarise_pharmgx, "prs": _summarise_prs, "nutrigx": _summarise_nutrigx,
                 "compare": _summarise_compare}
    completed, failed, mismatched = get_completed_skills(profile), failed_skills(profile), input_mismatches(profile)
    for skill, summarise in renderers.items():
        if skill in failed:
            lines.append(f"- **{SKILL_TITLES[skill]}**: Not available, the run failed")
            continue
        text = summarise(results) if skill in completed else None
        if text is None:
            lines.append(f"- **{SKILL_TITLES[skill]}**: Not yet assessed")
        else:
            lines.append(text + (" · ⚠️ from a different genotype file" if skill in mismatched else ""))
    lines.append("")
    return "\n".join(lines)


def _summarise_pharmgx(results: dict) -> str | None:
    summary = _dict(_get_nested(results, "pharmgx", "data", "summary"))
    pgx = _dict(_get_nested(results, "pharmgx", "data", "data"))
    if not summary and not pgx:
        return None
    counts = {key: len(drugs) for key, _, drugs in _drug_groups(pgx)}
    if not any(counts.values()):  # older records keep only the counts
        counts = {key: summary.get(f"drugs_{key}") for key, _ in DRUG_GROUPS}

    def count(key: str) -> str:
        value = _number(counts.get(key))
        return "unknown number of" if value is None else str(int(value))

    genes = _number(summary.get("genes_profiled"))
    genes = len(_dict(pgx.get("gene_profiles"))) if genes is None else int(genes)
    return (f"- **Pharmacogenomics**: {genes} genes profiled · {count('avoid')} drugs to avoid · "
            f"{count('caution')} use with caution · {count('standard')} standard use · "
            f"{count('indeterminate')} with no result (not a pass)")


def _summarise_prs(results: dict) -> str | None:
    scores = _get_prs_scores(results)
    if not scores:
        return None
    parts = []
    for score in scores:
        trait, scope, percentile = _cell(score.get("trait") or "Unknown"), score.get("_evidence_scope"), score["percentile"]
        if scope == "withheld":
            parts.append(f"{trait}: interpretation withheld")
        elif percentile is None:
            parts.append(f"{trait}: no usable percentile")
        elif scope:
            parts.append(f"{trait}: {scope} percentile ({_percentile(percentile)})")
        else:
            parts.append(f"{_cell(score.get('risk_category'))} {trait} risk ({_percentile(percentile)} percentile)")
    label = "Polygenic Scores" if any(s.get("_evidence_scope") for s in scores) else "Disease Risk"
    return f"- **{label}**: {' · '.join(parts)}"


def _summarise_nutrigx(results: dict) -> str | None:
    summary = _dict(_get_nested(results, "nutrigx", "data", "summary"))
    domains = _nutrition_domains(results)
    if not summary and not domains:
        return None
    tested, panel = _number(summary.get("panel_snps_tested")), _number(summary.get("panel_size"))
    snps = f" ({int(tested)} of {int(panel)} SNPs on this file)" if tested is not None and panel is not None else ""
    if not domains:
        return f"- **Nutrition**: domain scores not recorded{snps}"
    scored = {name: info for name, info in domains.items() if _number(info.get("score")) is not None}
    text = f"- **Nutrition**: {len(scored)} of {len(domains)} domains scored{snps}"
    if not scored:
        return text + " · no domain could be scored, which is not a normal result"
    found = []
    for category in ("Elevated", "Moderate"):
        names = [_cell(n) for n, info in scored.items() if info.get("category") == category]
        if names:
            found.append(f"{category.lower()}: {', '.join(names)}")
    return text + " · " + (" · ".join(found) if found else "none elevated among those scored")


def _summarise_compare(results: dict) -> str | None:
    compare = _dict(_get_nested(results, "compare", "data", "data"))
    if not compare:
        return None
    ancestry, refusal = _ancestry(compare)
    if ancestry:
        name, share = max(ancestry.items(), key=lambda item: item[1])
        return f"- **Ancestry**: Top component: {_cell(name)} ({share:.1%}), an estimate"
    compared = "IBS comparison completed" if compare.get("ibs_summary") or "ibs_score" in compare else "Results available"
    return f"- **Ancestry**: {compared}" + (", ancestry not estimated" if refusal else "")


def find_cross_domain_insights(profile: dict) -> str:
    """Genes with a usable call in both the medicine and the nutrition results."""
    lines = ["### Cross-Domain Insights", ""]
    results = _dict(profile.get("skill_results"))
    completed = get_completed_skills(profile)
    insights = []
    genes = _dict(_get_nested(results, "pharmgx", "data", "data", "gene_profiles"))
    calls = _dict(_get_nested(results, "nutrigx", "data", "data", "snp_calls"))
    found = {c.get("gene") for c in calls.values()
             if isinstance(c, dict) and c.get("status") == "found" and isinstance(c.get("gene"), str)}
    if "pharmgx" in completed and "nutrigx" in completed:
        for gene, use in CROSS_DOMAIN_GENES.items():
            info = _dict(genes.get(gene))
            phenotype = str(info.get("phenotype") or "")
            uncalled = not phenotype or info.get("diplotype") == "NOT_TESTED" or "indeterminate" in phenotype.lower()
            if gene in found and not uncalled:
                insights.append(f"- **{gene}** appears in pharmgx and nutrigx: {_cell(phenotype)}. "
                                f"Medicines: {use['pharmgx']}. Nutrition: {use['nutrigx']}.")
    lines.extend(insights or ["_No cross-domain gene overlaps detected in current results._"])
    lines.append("")
    return "\n".join(lines)


def render_pharmgx_section(profile: dict) -> str:
    """Render the pharmacogenomics section from profile data."""
    pgx = _section_data(profile, "pharmgx")
    if not pgx:
        return _missing_section(
            "Pharmacogenomics",
            "Run `clawbio.py run pharmgx --profile <your_profile.json>` to generate pharmacogenomic results.",
            "pharmgx" in failed_skills(profile),
        )

    lines = ["## Pharmacogenomics", ""]
    gene_profiles = _dict(pgx.get("gene_profiles"))
    if gene_profiles:
        lines += ["### Gene Profiles", "", "| Gene | Diplotype | Phenotype |", "|------|-----------|-----------|"]
        for gene, info in sorted(gene_profiles.items()):
            info = _dict(info)
            lines.append(f"| {_cell(gene)} | {_cell(info.get('diplotype'))} | {_cell(info.get('phenotype'))} |")
        lines.append("")

    groups = _drug_groups(pgx)
    if not any(drugs for _, _, drugs in groups):
        lines += ["_No drug results are recorded. This does not mean that every medicine is suitable._", ""]
    for key, title, drugs in groups:
        if not drugs:
            continue
        lines += [f"### {title} ({len(drugs)})", ""]
        if key not in ("avoid", "caution", "standard"):
            lines += ["This is not a pass. The file could not answer for these drugs. A clinical test can.", ""]
        lines += ["| Drug | Brand | Class | Gene | Recommendation |", "|------|-------|-------|------|----------------|"]
        fallback = "No result" if key == "indeterminate" else None
        for drug in drugs:
            cells = [drug.get("drug"), drug.get("brand"), drug.get("class"), drug.get("gene"),
                     drug.get("recommendation") or fallback]
            lines.append("| " + " | ".join(_cell(c) for c in cells) + " |")
        lines.append("")
    if any(drugs for key, _, drugs in groups if key in ("avoid", "caution")):
        lines += ["> Do not stop or change a medicine because of this table. Ask the prescriber, and confirm the "
                  "genotype with a clinical test first.", ""]
    return "\n".join(lines)


def render_prs_section(profile: dict) -> str:
    """Render the polygenic risk scores section from profile data."""
    if not _section_data(profile, "prs"):
        return _missing_section(
            "Polygenic Risk Scores",
            "Run `clawbio.py run prs --profile <your_profile.json>` to calculate polygenic risk scores.",
            "prs" in failed_skills(profile),
        )

    lines = ["## Polygenic Risk Scores", ""]
    scores = _get_prs_scores(_dict(profile.get("skill_results")))
    if not scores:
        lines += ["_PRS results present but no individual scores found._", ""]
        return "\n".join(lines)

    if any(_is_curated_panel(score) for score in scores):
        lines += ["> **Curated demo panel**: `CLAWBIO-*` rows are illustrative "
                  "ClawBio panels, not a PGS Catalog score. They use approximate "
                  "weights and must not be presented as a published PRS result.", ""]
    lines += ["| Score ID | Trait | Raw Score | Percentile | Risk Category |",
              "|----------|-------|-----------|------------|---------------|"]
    for score in scores:
        raw, percentile = score["raw_score"], score["percentile"]
        lines.append(f"| {_score_id(score)} | {_cell(score.get('trait'))} | {'—' if raw is None else f'{raw:.4f}'} "
                     f"| {'—' if percentile is None else _percentile(percentile)} | {_cell(score.get('risk_category'))} |")
    lines.append("")

    for score in scores:
        scope, trait = score.get("_evidence_scope"), _cell(score.get("trait") or "Unknown")
        if scope:
            label = {"withheld": "Interpretation withheld", "research": "Research percentile only",
                     "illustrative": "Illustrative synthetic result"}[scope]
            lines.append(f"> **{label}**: {trait}. No individual disease-risk conclusion.")
            reasons = _list(_dict(score.get("evidence_assessment")).get("reasons"))
            codes = [_cell(r.get("code")) for r in reasons if isinstance(r, dict) and r.get("code")]
            if scope == "withheld" and codes:
                lines.append("> Evidence reasons: " + ", ".join(codes))
            lines.append("")
        elif score["percentile"] is not None and score["percentile"] >= 90:
            lines += [f"> **Elevated risk**: {trait} at {_percentile(score['percentile'])} percentile "
                      f"({_score_id(score)}). This is a statistical association, not a diagnosis.", ""]
    return "\n".join(lines)


def render_nutrigx_section(profile: dict) -> str:
    """Render the nutrigenomics section from profile data."""
    if not _section_data(profile, "nutrigx"):
        return _missing_section(
            "Nutrigenomics",
            "Run `clawbio.py run nutrigx --profile <your_profile.json>` to generate nutrigenomic results.",
            "nutrigx" in failed_skills(profile),
        )

    lines = ["## Nutrigenomics", ""]
    domains = _nutrition_domains(_dict(profile.get("skill_results")))
    if not domains:
        lines += ["_No domain scores are recorded._", ""]
        return "\n".join(lines)
    lines += ["### Domain Risk Assessment", "", "| Domain | Score | Category | Coverage |",
              "|--------|-------|----------|----------|"]
    unscored = 0
    for domain, info in sorted(domains.items()):
        score = _number(info.get("score"))
        unscored += score is None
        lines.append(f"| {_cell(domain).replace('_', ' ').title()} | {'—' if score is None else f'{score:.1f}'} "
                     f"| {'Unknown' if score is None else _cell(info.get('category'))} | {_cell(info.get('coverage'))} |")
    lines.append("")
    if unscored:
        lines += [f"_Note: {unscored} of {len(domains)} domains lack sufficient SNP coverage. Unknown is not normal. "
                  f"A broader genotyping panel would improve coverage._", ""]
    return "\n".join(lines)


def render_ancestry_section(profile: dict) -> str:
    """Render the ancestry & relatedness section from profile data."""
    compare = _section_data(profile, "compare")
    if not compare:
        return _missing_section(
            "Ancestry & Relatedness",
            "Run `clawbio.py run compare --profile <your_profile.json>` to generate ancestry results.",
            "compare" in failed_skills(profile),
        )

    lines = ["## Ancestry & Relatedness", ""]
    summary = _dict(_get_nested(profile, "skill_results", "compare", "data", "summary"))
    ibs = _dict(compare.get("ibs_summary"))
    score = _number(compare.get("ibs_score"), 0, 1)
    if ibs:
        lines += ["### Identity-by-State (IBS) Comparison", "", f"- **SNPs compared**: {_count(ibs.get('total_snps_compared'))}"]
        for key, title in (("ibs2", "IBS2 (identical genotypes)"), ("ibs1", "IBS1 (one allele shared)"),
                           ("ibs0", "IBS0 (no alleles shared)")):
            share = _number(ibs.get(f"{key}_proportion"), 0, 1)
            if ibs.get(f"{key}_count") is not None:
                lines.append(f"- **{title}**: {_count(ibs[f'{key}_count'])}" + ("" if share is None else f" ({share:.1%})"))
        lines.append("")
    elif score is not None:
        # genome-compare writes the score to `data` and the SNP counts to `summary`.
        def snps(key: str) -> str:
            return _count(compare.get(key) if compare.get(key) is not None else summary.get(key))

        lines += ["### Identity-by-State (IBS) Comparison", "", f"- **IBS score**: {score:.4f}",
                  f"- **Overlapping SNPs**: {snps('n_overlap')}", f"- **Concordant genotypes**: {snps('n_concordant')}", ""]
    kinship = _dict(compare.get("kinship"))
    if kinship.get("relationship"):
        lines += [f"- **Relationship to the reference genome**: {_cell(kinship['relationship'])} "
                  f"(based on {_count(kinship.get('n_sites'))} SNPs)", ""]

    ancestry, refusal = _ancestry(compare)
    if ancestry:
        lines += ["### Ancestry Estimation", "", "| Population | Proportion |", "|------------|------------|"]
        lines += [f"| {_cell(pop)} | {share:.1%} |" for pop, share in sorted(ancestry.items(), key=lambda x: -x[1])]
        lines.append("")
    elif refusal:
        lines += ["### Ancestry Estimation", "", f"_Not estimated._ {refusal}", ""]

    ref = _dict(compare.get("reference_comparison"))
    if ref:
        lines += [f"### Comparison to {_cell(ref.get('reference_name') or 'Reference')}", ""]
        lines += [f"- **{_cell(k).replace('_', ' ').title()}**: {_cell(v)}" for k, v in ref.items() if k != "reference_name"]
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Report assembler
# ---------------------------------------------------------------------------


def generate_profile_report(profile: dict) -> str:
    """Combine all sections into a unified profile report."""
    meta = _dict(profile.get("metadata"))
    completed, failed = get_completed_skills(profile), failed_skills(profile)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    lines = ["# Your Genomic Profile", ""]
    if meta.get("synthetic") is True:
        lines += ["> **SYNTHETIC DEMO DATA.** This is not a real person, and nothing below applies to you.", ""]
    lines += [
        f"**Patient ID**: {_cell(meta.get('patient_id') or 'Unknown')}  |  **Date**: {now}  |  "
        f"**SNPs**: {len(_dict(profile.get('genotypes')))}",
        f"**Skills completed**: {', '.join(completed) if completed else 'none'} ({len(completed)} of {len(ALL_SKILLS)})",
        "",
    ]
    for warning in profile_warnings(profile):
        lines += [f"> ⚠️ **Warning**: {warning}", ""]
    lines += ["---", "", render_executive_summary(profile)]

    # Cross-domain insights (only if 2+ skills completed)
    if len(completed) >= 2:
        lines.append(find_cross_domain_insights(profile))
    lines += ["---", "", render_pharmgx_section(profile), render_prs_section(profile), render_nutrigx_section(profile),
              render_ancestry_section(profile)]

    lines += [
        "---", "", "## Methods", "",
        f"This report was generated by the ClawBio Profile Report skill (v{VERSION}). "
        "Results are synthesized from previously computed skill outputs stored in the "
        "PatientProfile JSON. No re-computation was performed.",
        "", "**Skills used**:",
    ]
    for skill in ALL_SKILLS:
        entry = _dict(_dict(profile.get("skill_results")).get(skill))
        version = _dict(entry.get("data")).get("version")
        status = "run failed" if skill in failed else "not run"
        if skill in completed:
            status = f"completed (v{_cell(version)}, run {_cell(str(entry.get('run_at') or '')[:10])})"
        lines.append(f"- `{skill}`: {status}")
    lines += ["", "---", "", "## Disclaimer", "", f"*{DISCLAIMER}*", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _get_nested(d: dict, *keys: str) -> Any:
    """Safely traverse nested dicts, returning None if any key is missing."""
    for key in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(key)
        if d is None:
            return None
    return d


def _dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _number(value: Any, low: float = -math.inf, high: float = math.inf) -> float | None:
    """The value if it is a finite number in range, else None. JSON from Python can hold NaN."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) and low <= value <= high else None


def _count(value: Any) -> str:
    number = _number(value, 0)
    return "not recorded" if number is None else f"{int(number):,}"


def _cell(value: Any) -> str:
    """One line of markdown-table-safe text."""
    text = " ".join(str(value).split()).replace("|", "\\|") if value is not None else ""
    return text or "—"


def _digest(value: Any) -> str:
    """Hex digest without its 'sha256:' prefix, or '' when it is too short to identify a file."""
    text = str(value or "").lower().removeprefix("sha256:")
    return text if re.fullmatch(r"[0-9a-f]{16,64}", text) else ""


def ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _percentile(value: float) -> str:
    """1st to 99th: a percentile rank never puts a person above everyone or below everyone."""
    return ordinal(max(1, min(99, round(value))))


def _score_id(score: dict) -> str:
    return _cell(score.get("score_id") or score.get("curated_panel_id") or score.get("pgs_id"))


def _section_data(profile: dict, skill: str) -> dict:
    if skill not in get_completed_skills(profile):
        return {}
    return _dict(_get_nested(profile, "skill_results", skill, "data", "data"))


def _nutrition_domains(results: dict) -> dict[str, dict]:
    scores = _dict(_get_nested(results, "nutrigx", "data", "data", "risk_scores"))
    return {name: info for name, info in scores.items() if isinstance(info, dict)}


def _ancestry(compare: dict) -> tuple[dict[str, float], str]:
    """(population shares, reason they are missing). genome-compare can refuse to estimate."""
    block = _dict(compare.get("ancestry"))
    shares = _dict(compare.get("ancestry_estimation")) or _dict(block.get("continental"))
    shares = {pop: s for pop, s in shares.items() if _number(s, 0, 1) is not None}
    if shares or not block:
        return shares, ""
    reason = str(block.get("method") or "genome-compare gave no estimate.").removeprefix("not estimated: ")
    return {}, _cell(reason)


def _missing_section(title: str, instruction: str, failed: bool = False) -> str:
    """Generate a placeholder section for a skill that hasn't been run."""
    state = "_Not available: the run failed._" if failed else "_Not yet assessed._"
    return f"""## {title}

{state} {instruction}

"""


# ---------------------------------------------------------------------------
# Demo profile builder
# ---------------------------------------------------------------------------


def build_demo_profile() -> dict:
    """Build a demo profile with synthetic results from all 4 skills.

    Uses the pre-built demo_full_profile.json if available, otherwise
    constructs one from DEMO001.json + synthetic PRS/compare data.
    """
    demo_path = _SCRIPT_DIR / "demo_full_profile.json"
    if demo_path.exists():
        return json.loads(demo_path.read_text(encoding="utf-8"))

    # Fallback: try DEMO001.json
    demo001 = _PROJECT_ROOT / "profiles" / "DEMO001.json"
    if demo001.exists():
        profile = json.loads(demo001.read_text(encoding="utf-8"))
        profile["metadata"]["synthetic"] = True
        # Add synthetic PRS if missing
        if "prs" not in profile.get("skill_results", {}):
            profile["skill_results"]["prs"] = _synthetic_prs()
        if "compare" not in profile.get("skill_results", {}):
            profile["skill_results"]["compare"] = _synthetic_compare()
        return profile

    # Minimal fallback
    return _minimal_demo_profile()


def _synthetic_prs() -> dict:
    """Generate synthetic PRS results for demo."""
    return {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "data": {
            "skill": "prs",
            "version": "0.2.0",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "input_checksum": "sha256:demo",
            "summary": {
                "scores_computed": 6,
                "traits_assessed": 6,
            },
            "data": {
                "scores": [
                    {
                        "score_id": "CLAWBIO-T2D-8",
                        "curated_panel_id": "CLAWBIO-T2D-8",
                        "pgs_id": None,
                        "curated_demo_panel": True,
                        "legacy_pgs_id": "PGS000013",
                        "legacy_pgs_compatibility": False,
                        "pgs_catalog_id": None,
                        "trait": "Type 2 diabetes",
                        "raw_score": 0.83,
                        "z_score": -0.97,
                        "percentile": 14.0,
                        "risk_category": "Low",
                        "variants_used": 6,
                        "variants_total": 8,
                    },
                    {
                        "score_id": "CLAWBIO-AF-12",
                        "curated_panel_id": "CLAWBIO-AF-12",
                        "pgs_id": None,
                        "curated_demo_panel": True,
                        "legacy_pgs_id": "PGS000011",
                        "legacy_pgs_compatibility": False,
                        "pgs_catalog_id": None,
                        "trait": "Atrial fibrillation",
                        "raw_score": 1.12,
                        "z_score": 2.04,
                        "percentile": 98.0,
                        "risk_category": "Elevated",
                        "variants_used": 9,
                        "variants_total": 12,
                    },
                    {
                        "score_id": "CLAWBIO-CAD-46",
                        "curated_panel_id": "CLAWBIO-CAD-46",
                        "pgs_id": None,
                        "curated_demo_panel": True,
                        "legacy_pgs_id": "PGS000004",
                        "legacy_pgs_compatibility": False,
                        "pgs_catalog_id": None,
                        "trait": "Coronary artery disease",
                        "raw_score": 2.91,
                        "z_score": 0.25,
                        "percentile": 60.0,
                        "risk_category": "Average",
                        "variants_used": 30,
                        "variants_total": 46,
                    },
                    {
                        "score_id": "CLAWBIO-BC-77",
                        "curated_panel_id": "CLAWBIO-BC-77",
                        "pgs_id": None,
                        "curated_demo_panel": True,
                        "legacy_pgs_id": "PGS000001",
                        "legacy_pgs_compatibility": False,
                        "pgs_catalog_id": "PGS000001",
                        "trait": "Breast cancer",
                        "raw_score": 4.01,
                        "z_score": -0.41,
                        "percentile": 34.0,
                        "risk_category": "Average",
                        "variants_used": 52,
                        "variants_total": 77,
                    },
                    {
                        "score_id": "CLAWBIO-PC-147",
                        "curated_panel_id": "CLAWBIO-PC-147",
                        "pgs_id": None,
                        "curated_demo_panel": True,
                        "legacy_pgs_id": "PGS000057",
                        "legacy_pgs_compatibility": False,
                        "pgs_catalog_id": None,
                        "trait": "Prostate cancer",
                        "raw_score": 7.45,
                        "z_score": 0.61,
                        "percentile": 73.0,
                        "risk_category": "Average",
                        "variants_used": 98,
                        "variants_total": 147,
                    },
                    {
                        "score_id": "CLAWBIO-BMI-97",
                        "curated_panel_id": "CLAWBIO-BMI-97",
                        "pgs_id": None,
                        "curated_demo_panel": True,
                        "legacy_pgs_id": "PGS000039",
                        "legacy_pgs_compatibility": False,
                        "pgs_catalog_id": None,
                        "trait": "Body mass index",
                        "raw_score": 2.76,
                        "z_score": -0.52,
                        "percentile": 30.0,
                        "risk_category": "Low",
                        "variants_used": 65,
                        "variants_total": 97,
                    },
                ],
            },
        },
    }


def _synthetic_compare() -> dict:
    """Generate synthetic genome-compare results for demo."""
    return {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "data": {
            "skill": "compare",
            "version": "0.2.0",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "input_checksum": "sha256:demo",
            "summary": {
                "total_snps_compared": 287432,
                "ibs2_proportion": 0.712,
            },
            "data": {
                "ibs_summary": {
                    "total_snps_compared": 287432,
                    "ibs2_count": 204651,
                    "ibs2_proportion": 0.712,
                    "ibs1_count": 72843,
                    "ibs1_proportion": 0.253,
                    "ibs0_count": 9938,
                    "ibs0_proportion": 0.035,
                },
                "ancestry_estimation": {
                    "European": 0.82,
                    "South Asian": 0.09,
                    "East Asian": 0.04,
                    "African": 0.03,
                    "Americas": 0.02,
                },
                "reference_comparison": {
                    "reference_name": "George Church",
                    "kinship_coefficient": 0.0012,
                    "relationship": "Unrelated",
                },
            },
        },
    }


def _minimal_demo_profile() -> dict:
    """Construct a minimal demo profile when no source files exist."""
    profile = {
        "metadata": {
            "patient_id": "DEMO001",
            "input_file": "demo_patient.txt",
            "checksum": "demo",
            "synthetic": True,
            "upload_date": datetime.now(timezone.utc).isoformat(),
        },
        "genotypes": {f"rs{i}": {"chrom": "1", "pos": i * 1000, "genotype": "AG"} for i in range(1, 31)},
        "ancestry": None,
        "skill_results": {},
    }
    profile["skill_results"]["prs"] = _synthetic_prs()
    profile["skill_results"]["compare"] = _synthetic_compare()
    return profile


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def _write_reproducibility_bundle(
    output_dir: Path, profile_path: Path | None, inputs: dict[str, str], *, demo: bool,
) -> None:
    """Record the input identity and a portable replay of report synthesis."""
    repo_root = _PROJECT_ROOT.resolve()
    args: list[str | ReproPath] = ["--demo"] if demo else ["--profile"]
    if not demo:
        if profile_path is None:
            raise ValueError("A profile path is required for non-demo replay.")
        profile_path = profile_path.resolve()
        if profile_path.is_relative_to(repo_root):
            relative = profile_path.relative_to(repo_root).as_posix()
            args.append(ReproShell(f'"$CLAWBIO_ROOT"/{shlex.quote(relative)}'))
        else:
            args.append(str(profile_path))
    args.extend(["--output", ReproPath(output_dir, "output_dir")])
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/profile-report/profile_report.py"),
            args=args,
            comment="Reproduce this profile-report synthesis",
        ),
        repo_root=repo_root,
    )
    write_environment_yml(
        output_dir, env_name="clawbio-profile-report", pip_deps=[],
        python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
    )
    repro_dir = output_dir / "reproducibility"
    write_text_lf_atomic(repro_dir / "inputs.json", json.dumps(inputs, indent=2) + "\n")
    write_checksums(
        [output_dir / "profile_report.md", output_dir / "result.json",
         repro_dir / "commands.sh", repro_dir / "environment.yml", repro_dir / "inputs.json"],
        output_dir, anchor=output_dir,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Profile Report — unified personal genomic profile report",
    )
    parser.add_argument(
        "--profile", "-p", "--input", dest="profile",
        help="Path to PatientProfile JSON file (not a genotype file)",
    )
    parser.add_argument(
        "--output", "-o",
        default=".",
        help="Output directory for report files (default: current directory)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run with demo data (synthetic full profile)",
    )
    args = parser.parse_args()

    if not args.demo and not args.profile:
        parser.error("Provide --profile <path> or --demo")

    # Load profile
    if args.demo:
        print("Loading demo profile...")
        profile = build_demo_profile()
        demo_file = _SCRIPT_DIR / "demo_full_profile.json"
        profile_path = demo_file if demo_file.exists() else None
    else:
        print(f"Loading profile: {args.profile}")
        try:
            profile = load_profile(args.profile)
        except (ValueError, OSError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)
        profile_path = Path(args.profile).resolve()

    if profile_path is not None:
        inputs = {
            "input_sha256": sha256_file(profile_path),
            "input_kind": "demo-file" if args.demo else "profile-file",
            "checksum_kind": "file-bytes",
        }
    else:
        canonical = json.dumps(profile, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        inputs = {
            "input_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            "input_kind": "generated-demo",
            "checksum_kind": "canonical-json",
        }

    # Generate report
    completed = get_completed_skills(profile)
    patient_id = profile.get("metadata", {}).get("patient_id", "Unknown")
    print(f"Patient: {patient_id} | Skills completed: {completed}")

    report_md = generate_profile_report(profile)
    warnings = profile_warnings(profile)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)

    # Write output
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    report_path = out_dir / "profile_report.md"
    report_path.write_text(report_md, encoding="utf-8")
    print(f"Report written: {report_path}")

    # Write result.json
    write_result_json(
        output_dir=out_dir,
        skill="profile-report",
        version=VERSION,
        summary={
            "patient_id": patient_id,
            "skills_completed": completed,
            "skills_total": len(ALL_SKILLS),
            "genotype_count": len(profile.get("genotypes", {})),
        },
        data={
            "report_file": "profile_report.md",
            "skills_completed": completed,
            "skills_missing": [s for s in ALL_SKILLS if s not in completed],
            "skills_failed": failed_skills(profile),
            "warnings": warnings,
        },
        input_checksum=inputs["input_sha256"],
    )
    print(f"Result JSON written: {out_dir / 'result.json'}")
    _write_reproducibility_bundle(out_dir, profile_path, inputs, demo=args.demo)
    print("Done.")


if __name__ == "__main__":
    main()
