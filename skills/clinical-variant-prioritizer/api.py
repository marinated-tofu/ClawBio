"""Importable API for the clinical-variant-prioritizer skill.

Looks up a genotype dict in a small panel of known clinical variants and ranks
what is carried by inheritance, zygosity, ClinVar class and gnomAD frequency.

Usage::

    from api import run
    result = run({"rs28941785": "CT", "rs1800562": "GG"})
"""
from __future__ import annotations

import sys
from pathlib import Path

_SKILL_DIR = Path(__file__).resolve().parent
if str(_SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(_SKILL_DIR))
if str(_SKILL_DIR.parents[1]) not in sys.path:
    sys.path.insert(0, str(_SKILL_DIR.parents[1]))

from clawbio.common.report import skill_version  # noqa: E402
from prioritize import build_headline, load_panel, screen  # noqa: E402

VERSION = skill_version(__file__)
METHOD = (
    "Fixed panel of known variants, ranked by inheritance and zygosity, then ClinVar class, then gnomAD "
    "frequency. After the pathogenicity screen of Corpas et al. 2021 (Front Genet 12:535123), which used "
    "far larger gene lists."
)
_DEFAULT_PANEL = _SKILL_DIR / "reference" / "clinical_panel.json"


def run(genotypes: dict[str, str], options: dict | None = None) -> dict:
    """Run the clinical-variant prioritisation screen on a genotype dict.

    Args:
        genotypes: {rsid_or_variant_id: genotype_str} (e.g. {"rs28941785": "CT"}).
        options: Optional dict. Recognised keys:
            - 'panel_path': custom clinical panel JSON (default: built-in panel).
            - 'input_type': "array" or "sequencing"; anything else counts as unknown.

    Returns:
        dict with keys: skill, version, method, summary, findings (ranked),
        headline, disclaimer.
    """
    options = options or {}
    panel_path = Path(options.get("panel_path") or _DEFAULT_PANEL)
    if not panel_path.exists():
        raise FileNotFoundError(f"Clinical panel not found at {panel_path}")

    panel = load_panel(panel_path)
    findings, summary = screen(genotypes, panel, options.get("input_type"))

    return {
        "skill": "clinical-variant-prioritizer",
        "version": VERSION,
        "method": METHOD,
        "summary": summary,
        "findings": findings,
        "headline": build_headline(summary),
        "disclaimer": (
            "Research and educational use only. Not a clinical diagnosis. "
            f"This checks {len(panel)} known variants and no others, so a clear result does not "
            "rule out a disease-causing variant in these genes or any other. Confirm any finding with an accredited clinical assay."
        ),
    }
