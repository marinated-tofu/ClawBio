"""Importable API for the genome-compare skill.

Allows other skills and the orchestrator to invoke genome comparison
programmatically without shelling out to the CLI.

Usage::

    from skills.genome_compare.api import run

    result = run(genotypes={"rs1234": "AA", "rs5678": "AG"})
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

# Ensure project root is on sys.path for shared imports
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.parsers import (
    parse_genetic_file,
    genotypes_to_simple,
    genotypes_to_positions,
)

try:
    from .genome_compare import (
        REFERENCE_FILE,
        AIMS_PANEL_FILE,
        compute_ibs,
        compute_kinship,
        estimate_ancestry,
        load_aims_panel,
        _parse_genotype_file,
    )
except ImportError:
    from genome_compare import (  # type: ignore[no-redef]
        REFERENCE_FILE,
        AIMS_PANEL_FILE,
        compute_ibs,
        compute_kinship,
        estimate_ancestry,
        load_aims_panel,
        _parse_genotype_file,
    )


def run(genotypes: dict[str, str], options: dict | None = None) -> dict:
    """Run genome comparison on a genotype dict.

    Args:
        genotypes: Mapping of rsid -> genotype string (e.g. ``{"rs1234": "AA"}``).
        options: Optional settings:
            - ``reference_path``: Path to reference genome file.
            - ``aims_path``: Path to AIMs panel JSON.
            - ``positions``: {rsid: {"chrom": str, "pos": int}} for the supplied genotypes. When
              it is absent the reference file's own positions are used for the shared rsIDs, so
              the per-chromosome table and the autosome-only kinship filter still work.

    Returns:
        dict with keys: ``ibs_score``, ``n_overlap``, ``n_concordant``,
        ``per_chrom``, ``kinship``, ``ancestry``.
    """
    options = options or {}

    reference_path = Path(options.get("reference_path", str(REFERENCE_FILE)))
    aims_path = Path(options.get("aims_path", str(AIMS_PANEL_FILE)))

    # Parse reference genome
    ref_geno, ref_pos = _parse_genotype_file(reference_path)

    # Positions for the supplied genotypes. Without them every site landed in the "?" chromosome
    # and kinship could not drop X, Y and MT, so this used to report no kinship at all.
    user_pos: dict[str, dict] = dict(options.get("positions") or {})
    for rsid in genotypes:
        if rsid not in user_pos and rsid in ref_pos:
            user_pos[rsid] = ref_pos[rsid]

    # Compute IBS and kinship
    ibs_score, n_overlap, n_concordant, per_chrom = compute_ibs(
        genotypes, ref_geno, user_pos or None
    )
    kinship = compute_kinship(genotypes, ref_geno, user_pos or None)

    # Estimate ancestry
    aims_panel, populations = load_aims_panel(aims_path)
    user_ancestry = estimate_ancestry(genotypes, aims_panel, populations)

    return {
        "ibs_score": ibs_score,
        "n_overlap": n_overlap,
        "n_concordant": n_concordant,
        "per_chrom": per_chrom,
        "kinship": kinship,
        "ancestry": user_ancestry,
    }
